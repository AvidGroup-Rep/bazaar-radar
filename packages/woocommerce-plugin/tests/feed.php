<?php
// Run with wp eval-file on a disposable WooCommerce site with the bridge active.
defined( 'ABSPATH' ) || exit;
$product = new WC_Product_Simple();
$product->set_name( 'Feed cache regression' );
$product->set_status( 'publish' );
$request = new WP_REST_Request( 'GET', '/bazaar-radar/v1/acp-feed' );
$request->set_param( 'per_page', 7 );
try {
	foreach ( array( '39.99', '49.95' ) as $price ) {
		$product->set_regular_price( $price );
		$product->save();
		$response = rest_do_request( $request );
		$items    = array_column( $response->get_data()['items'], 'price', 'item_id' );
		$actual   = $items[ $product->get_id() ] ?? 'missing';
		echo $response->get_status() . ' ' . $actual . PHP_EOL;
		if ( $actual !== $price . ' USD' ) {
			throw new RuntimeException( 'Expected ' . $price . ' USD' );
		}
		$request->set_header( 'If-None-Match', $response->get_headers()['ETag'] );
		if ( rest_do_request( $request )->get_status() !== 304 ) {
			throw new RuntimeException( 'Expected 304 for unchanged feed' );
		}
	}
	$product->set_stock_status( 'outofstock' );
	$product->save();
	$response = rest_do_request( $request );
	$stock    = array_column( $response->get_data()['items'], 'availability', 'item_id' );
	if ( 'out_of_stock' !== ( $stock[ $product->get_id() ] ?? '' ) ) {
		throw new RuntimeException( 'Stock update missing' );
	}
	echo "Stock and ETag checks passed\n";
} finally {
	$product->delete( true );
}
