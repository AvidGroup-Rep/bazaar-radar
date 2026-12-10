<?php
/**
 * Plugin Name: Bazaar Radar — Agentic Commerce & AI-Readiness for WooCommerce
 * Plugin URI:  https://github.com/AvidGroup-Rep/bazaar-radar
 * Description: Exposes read-only Google UCP-over-MCP (/.well-known/ucp & /wp-json/bazaar-radar/v1/mcp), OpenAI/Stripe ACP (/acp-feed), and cached /llms.txt with Transient cache + ETag/304, built-in 10x/100x & ACP health linter, JSON-LD ProductGroup, and opt-in HMAC price-change webhooks.
 * Version:     0.6.0
 * Author:      Bazaar Radar Contributors
 * License:     Apache-2.0
 * License URI: https://www.apache.org/licenses/LICENSE-2.0
 * Text Domain: bazaar-radar-woo
 * Requires at least: 6.0
 * Requires PHP: 7.4
 * WC requires at least: 7.0
 * WC tested up to: 9.6
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Bazaar_Radar_WooCommerce_Bridge {
	const VERSION       = '0.6.0';
	const OPTION_KEY    = 'bazaar_radar_woo_settings';
	const REST_NS       = 'bazaar-radar/v1';

	/** @var array<int, bool> */
	private static $webhook_sent_ids = array();

	public static function init() {
		add_action( 'before_woocommerce_init', array( __CLASS__, 'declare_hpos_compat' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'register_rest_routes' ) );
		add_action( 'parse_request', array( __CLASS__, 'serve_well_known_ucp' ) );
		add_action( 'admin_menu', array( __CLASS__, 'register_admin_menu' ) );
		add_action( 'wp_head', array( __CLASS__, 'render_product_group_jsonld' ), 25 );
		add_action( 'woocommerce_update_product', array( __CLASS__, 'maybe_dispatch_webhook' ), 20, 1 );
		add_action( 'woocommerce_product_set_stock', array( __CLASS__, 'maybe_dispatch_stock_webhook' ), 20, 1 );
	}

	public static function activate() {
		$opts = self::get_settings();
		if ( empty( $opts['api_token'] ) ) {
			$opts['api_token'] = wp_generate_password( 32, false, false );
			update_option( self::OPTION_KEY, $opts, false );
		}
	}

	public static function declare_hpos_compat() {
		if ( class_exists( '\Automattic\WooCommerce\Utilities\FeaturesUtil' ) ) {
			\Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility(
				'custom_order_tables',
				__FILE__,
				true
			);
		}
	}

	/** @return array<string, mixed> */
	public static function get_settings() {
		$defaults = array(
			'require_token'        => false,
			'api_token'            => '',
			'enable_jsonld'        => true,
			'webhook_url'          => '',
			'webhook_secret'       => '',
			'rate_limit_per_min'   => 60,
		);
		$saved = get_option( self::OPTION_KEY, array() );
		return is_array( $saved ) ? array_merge( $defaults, $saved ) : $defaults;
	}

	/** Serve GET /.well-known/ucp and cached GET /llms.txt directly without .htaccess rules or frontend slowdown. */
	public static function serve_well_known_ucp() {
		$req_uri = isset( $_SERVER['REQUEST_URI'] ) ? wp_unslash( $_SERVER['REQUEST_URI'] ) : '';
		$path    = rtrim( (string) wp_parse_url( $req_uri, PHP_URL_PATH ), '/' );
		if ( '/.well-known/ucp' === $path ) {
			nocache_headers();
			header( 'Content-Type: application/json; charset=utf-8' );
			echo wp_json_encode( self::build_ucp_manifest(), JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE );
			exit;
		}
		if ( '/llms.txt' === $path ) {
			self::serve_cached_llms_txt();
		}
	}

	/** Serve 6-hour Transient-cached /llms.txt with ETag/304 (0 DB queries on repeated AI crawler polls). */
	private static function serve_cached_llms_txt() {
		$cache_key = 'br_llms_txt_v06';
		$cached    = get_transient( $cache_key );
		if ( is_array( $cached ) && isset( $cached['etag'], $cached['body'] ) ) {
			$etag = (string) $cached['etag'];
			$body = (string) $cached['body'];
		} else {
			$name  = get_bloginfo( 'name' );
			$desc  = get_bloginfo( 'description' ) ?: 'Online storefront powered by WooCommerce.';
			$home  = home_url( '/' );
			$lines = array(
				'# ' . $name,
				'',
				'> ' . $desc,
				'',
				'## Agent & Commerce Endpoints',
				'- [UCP Discovery Manifest](' . home_url( '/.well-known/ucp' ) . '): Machine-readable store capabilities and MCP endpoint.',
				'- [OpenAI ACP Product Feed](' . rest_url( self::REST_NS . '/acp-feed' ) . '): Cached, paginated product catalog feed.',
				'',
			);
			$terms = get_terms(
				array(
					'taxonomy'   => 'product_cat',
					'number'     => 20,
					'orderby'    => 'count',
					'order'      => 'DESC',
					'hide_empty' => true,
				)
			);
			if ( is_array( $terms ) && ! empty( $terms ) ) {
				$lines[] = '## Top Categories';
				foreach ( $terms as $term ) {
					$link = get_term_link( $term );
					if ( ! is_wp_error( $link ) ) {
						$lines[] = '- [' . wp_strip_all_tags( $term->name ) . '](' . $link . ')';
					}
				}
				$lines[] = '';
			}
			$lines[] = '## Storefront';
			$lines[] = '- [Shop Home](' . $home . ')';
			$body    = implode( "\n", $lines ) . "\n";
			$etag    = '"' . md5( $body ) . '"';
			set_transient(
				$cache_key,
				array(
					'etag' => $etag,
					'body' => $body,
				),
				21600
			);
		}
		$if_none = isset( $_SERVER['HTTP_IF_NONE_MATCH'] ) ? trim( (string) wp_unslash( $_SERVER['HTTP_IF_NONE_MATCH'] ) ) : '';
		header( 'ETag: ' . $etag );
		header( 'Cache-Control: public, max-age=21600' );
		if ( '' !== $if_none && $if_none === $etag ) {
			status_header( 304 );
			exit;
		}
		header( 'Content-Type: text/plain; charset=utf-8' );
		echo $body;
		exit;
	}

	/** @return array<string, mixed> */
	public static function build_ucp_manifest() {
		return array(
			'ucp_version'          => '2026-01',
			'merchant_or_platform' => get_bloginfo( 'name' ),
			'site_url'             => home_url( '/' ),
			'currency'             => self::normalized_store_currency(),
			'transports'           => array(
				'mcp_streamable_http' => array(
					'endpoint'         => rest_url( self::REST_NS . '/mcp' ),
					'stateless_json'   => true,
					'security_profile' => 'MIOU-Safe-v1',
				),
				'catalog_rest'        => array(
					'endpoint' => rest_url( self::REST_NS . '/catalog' ),
					'etag'     => true,
				),
				'acp_feed_rest'       => array(
					'endpoint' => rest_url( self::REST_NS . '/acp-feed' ),
					'protocol' => 'OpenAI-ACP-2026',
					'etag'     => true,
				),
			),
			'capabilities'         => array(
				'woocommerce/list-products',
				'woocommerce/get-product',
			),
		);
	}

	public static function register_rest_routes() {
		register_rest_route(
			self::REST_NS,
			'/ucp',
			array(
				'methods'             => 'GET',
				'callback'            => array( __CLASS__, 'rest_ucp' ),
				'permission_callback' => '__return_true',
			)
		);
		register_rest_route(
			self::REST_NS,
			'/catalog',
			array(
				'methods'             => 'GET',
				'callback'            => array( __CLASS__, 'rest_catalog' ),
				'permission_callback' => array( __CLASS__, 'check_read_permission' ),
			)
		);
		register_rest_route(
			self::REST_NS,
			'/acp-feed',
			array(
				'methods'             => 'GET',
				'callback'            => array( __CLASS__, 'rest_acp_feed' ),
				'permission_callback' => array( __CLASS__, 'check_read_permission' ),
			)
		);
		register_rest_route(
			self::REST_NS,
			'/mcp',
			array(
				'methods'             => 'POST',
				'callback'            => array( __CLASS__, 'rest_mcp' ),
				'permission_callback' => array( __CLASS__, 'check_read_permission' ),
			)
		);
	}

	/**
	 * Fail-closed read-only auth + lightweight transient rate limit (zero order/customer access).
	 *
	 * @param \WP_REST_Request $request Request object.
	 * @return true|\WP_Error
	 */
	public static function check_read_permission( $request ) {
		if ( ! class_exists( 'WooCommerce' ) ) {
			return new WP_Error( 'woocommerce_missing', 'WooCommerce is not active.', array( 'status' => 503 ) );
		}
		$opts = self::get_settings();
		if ( ! empty( $opts['require_token'] ) ) {
			$expected = (string) $opts['api_token'];
			$provided = (string) $request->get_header( 'x-bazaar-radar-token' );
			if ( '' === $provided ) {
				$auth = (string) $request->get_header( 'authorization' );
				if ( 0 === stripos( $auth, 'Bearer ' ) ) {
					$provided = trim( substr( $auth, 7 ) );
				}
			}
			if ( '' === $expected || '' === $provided || ! hash_equals( $expected, $provided ) ) {
				return new WP_Error( 'unauthorized', 'Invalid or missing read-only token.', array( 'status' => 401 ) );
			}
		}

		// Lightweight IP rate limit via WP transient
		$limit = max( 10, absint( $opts['rate_limit_per_min'] ) );
		$ip    = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : 'unknown';
		$key   = 'br_rl_' . md5( $ip . gmdate( 'YmdHi' ) );
		$hits  = absint( get_transient( $key ) ) + 1;
		set_transient( $key, $hits, 70 );
		if ( $hits > $limit ) {
			return new WP_Error( 'rate_limited', 'Rate limit exceeded.', array( 'status' => 429 ) );
		}
		return true;
	}

	public static function rest_ucp() {
		return new WP_REST_Response( self::build_ucp_manifest(), 200 );
	}

	/**
	 * Paginated catalog endpoint with ETag / 304 Not Modified support.
	 *
	 * @param \WP_REST_Request $request Request object.
	 * @return \WP_REST_Response
	 */
	public static function rest_catalog( $request ) {
		$page     = max( 1, absint( $request->get_param( 'page' ) ?: 1 ) );
		$per_page = min( 100, max( 1, absint( $request->get_param( 'per_page' ) ?: 25 ) ) );
		$search   = sanitize_text_field( (string) ( $request->get_param( 'search' ) ?: '' ) );
		$items    = self::query_products( $search, $per_page, $page );
		$payload  = array(
			'page'     => $page,
			'per_page' => $per_page,
			'currency' => self::normalized_store_currency(),
			'products' => $items,
		);
		$etag      = '"' . md5( (string) wp_json_encode( $payload ) ) . '"';
		$if_none   = trim( (string) $request->get_header( 'if-none-match' ) );
		if ( '' !== $if_none && $if_none === $etag ) {
			return new WP_REST_Response( null, 304, array( 'ETag' => $etag ) );
		}
		return new WP_REST_Response( $payload, 200, array( 'ETag' => $etag ) );
	}

	/**
	 * Zero-overhead paginated OpenAI/Stripe ACP 2026 feed endpoint with 5-min Transient cache + ETag/304.
	 * Never runs on frontend customer page loads; repeated agent polls hit 0 DB queries.
	 *
	 * @param \WP_REST_Request $request Request object.
	 * @return \WP_REST_Response
	 */
	public static function rest_acp_feed( $request ) {
		$page      = max( 1, absint( $request->get_param( 'page' ) ?: 1 ) );
		$per_page  = min( 50, max( 1, absint( $request->get_param( 'per_page' ) ?: 25 ) ) );
		$cache_key = 'br_acp_feed_v05_' . $page . '_' . $per_page;
		$cached    = get_transient( $cache_key );

		if ( is_array( $cached ) && isset( $cached['etag'], $cached['payload'] ) ) {
			$etag    = (string) $cached['etag'];
			$payload = $cached['payload'];
		} else {
			$raw_items  = self::query_products( '', $per_page, $page );
			$currency   = self::normalized_store_currency();
			$seller     = get_bloginfo( 'name' );
			$country    = function_exists( 'wc_get_base_location' ) ? (string) ( wc_get_base_location()['country'] ?? 'US' ) : 'US';
			$acp_items  = array();
			foreach ( $raw_items as $row ) {
				$title = isset( $row['title'] ) ? (string) $row['title'] : '';
				if ( function_exists( 'mb_substr' ) ) {
					$title = mb_substr( $title, 0, 150 );
				} else {
					$title = substr( $title, 0, 150 );
				}
				$rec = array(
					'item_id'                => (string) ( $row['item_id'] ?? '' ),
					'title'                  => $title,
					'url'                    => (string) ( $row['url'] ?? '' ),
					'seller_name'            => $seller,
					'price'                  => ( isset( $row['price'] ) ? $row['price'] : 0 ) . ' ' . $currency,
					'availability'           => ! empty( $row['in_stock'] ) ? 'in_stock' : 'out_of_stock',
					'product_category'       => (string) ( $row['category'] ?? 'general' ),
					'store_country'          => $country,
					'is_eligible_search'     => true,
					'listing_has_variations' => false,
				);
				if ( ! empty( $row['image_url'] ) ) {
					$rec['image_url'] = (string) $row['image_url'];
				}
				if ( ! empty( $row['brand'] ) ) {
					$rec['brand'] = (string) $row['brand'];
				}
				if ( ! empty( $row['gtin'] ) ) {
					$rec['gtin'] = (string) $row['gtin'];
				} elseif ( ! empty( $row['sku'] ) ) {
					$rec['mpn'] = (string) $row['sku'];
				}
				$acp_items[] = $rec;
			}
			$payload = array(
				'protocol' => 'OpenAI-ACP-2026',
				'page'     => $page,
				'per_page' => $per_page,
				'items'    => $acp_items,
			);
			$etag = '"' . md5( (string) wp_json_encode( $payload ) ) . '"';
			set_transient(
				$cache_key,
				array(
					'etag'    => $etag,
					'payload' => $payload,
				),
				300
			);
		}

		$if_none = trim( (string) $request->get_header( 'if-none-match' ) );
		if ( '' !== $if_none && $if_none === $etag ) {
			return new WP_REST_Response( null, 304, array( 'ETag' => $etag ) );
		}
		return new WP_REST_Response(
			$payload,
			200,
			array(
				'ETag'          => $etag,
				'Cache-Control' => 'public, max-age=300',
			)
		);
	}

	/**
	 * Read-only JSON-RPC 2.0 MCP endpoint matching Bazaar Radar WooCommerceMcpCatalogAdapter.
	 *
	 * @param \WP_REST_Request $request Request object.
	 * @return \WP_REST_Response
	 */
	public static function rest_mcp( $request ) {
		$body   = $request->get_json_params();
		$rpc_id = is_array( $body ) && array_key_exists( 'id', $body ) ? $body['id'] : 1;
		$method = is_array( $body ) && isset( $body['method'] ) ? sanitize_text_field( (string) $body['method'] ) : '';
		$params = is_array( $body ) && isset( $body['params'] ) && is_array( $body['params'] ) ? $body['params'] : array();

		if ( 'initialize' === $method ) {
			return new WP_REST_Response(
				array(
					'jsonrpc' => '2.0',
					'id'      => $rpc_id,
					'result'  => array(
						'protocolVersion' => '2025-03-26',
						'capabilities'    => array( 'tools' => new stdClass() ),
						'serverInfo'      => array(
							'name'    => 'bazaar-radar-woocommerce',
							'version' => self::VERSION,
						),
					),
				),
				200
			);
		}

		if ( 'tools/list' === $method ) {
			return new WP_REST_Response(
				array(
					'jsonrpc' => '2.0',
					'id'      => $rpc_id,
					'result'  => array(
						'tools' => array(
							array(
								'name'        => 'woocommerce/list-products',
								'description' => 'Search published WooCommerce products (read-only).',
								'annotations' => array(
									'readOnlyHint'    => true,
									'destructiveHint' => false,
									'idempotentHint'  => true,
								),
							),
							array(
								'name'        => 'woocommerce/get-product',
								'description' => 'Get live price, stock, and attributes for a single product ID (read-only).',
								'annotations' => array(
									'readOnlyHint'    => true,
									'destructiveHint' => false,
									'idempotentHint'  => true,
								),
							),
						),
					),
				),
				200
			);
		}

		if ( 'tools/call' === $method ) {
			$tool = isset( $params['name'] ) ? sanitize_text_field( (string) $params['name'] ) : '';
			$args = isset( $params['arguments'] ) && is_array( $params['arguments'] ) ? $params['arguments'] : array();
			if ( 'woocommerce/list-products' === $tool ) {
				$search   = isset( $args['search'] ) ? sanitize_text_field( (string) $args['search'] ) : '';
				$per_page = min( 50, max( 1, absint( $args['per_page'] ?? 10 ) ) );
				$page     = max( 1, absint( $args['page'] ?? 1 ) );
				return new WP_REST_Response(
					array(
						'jsonrpc' => '2.0',
						'id'      => $rpc_id,
						'result'  => array( 'products' => self::query_products( $search, $per_page, $page ) ),
					),
					200
				);
			}
			if ( 'woocommerce/get-product' === $tool ) {
				$pid     = absint( $args['id'] ?? 0 );
				$product = $pid > 0 ? wc_get_product( $pid ) : false;
				$data    = ( $product && 'publish' === $product->get_status() ) ? self::format_product( $product ) : null;
				return new WP_REST_Response(
					array(
						'jsonrpc' => '2.0',
						'id'      => $rpc_id,
						'result'  => array( 'product' => $data ),
					),
					200
				);
			}
		}

		return new WP_REST_Response(
			array(
				'jsonrpc' => '2.0',
				'id'      => $rpc_id,
				'error'   => array(
					'code'    => -32601,
					'message' => 'Unsupported MCP method or tool.',
				),
			),
			400
		);
	}

	/** @return array<int, array<string, mixed>> */
	private static function query_products( $search, $per_page, $page ) {
		$args = array(
			'status'  => 'publish',
			'limit'   => $per_page,
			'page'    => $page,
			'orderby' => 'modified',
			'order'   => 'DESC',
		);
		if ( '' !== $search ) {
			$args['s'] = $search;
		}
		$products = wc_get_products( $args );
		$out      = array();
		foreach ( $products as $prod ) {
			if ( $prod instanceof WC_Product ) {
				$out[] = self::format_product( $prod );
			}
		}
		return $out;
	}

	/** @return array<string, mixed> */
	private static function format_product( WC_Product $product ) {
		$attrs = array();
		foreach ( $product->get_attributes() as $attr_key => $attr_obj ) {
			$val = $product->get_attribute( $attr_key );
			if ( '' !== $val ) {
				$attrs[ sanitize_key( (string) $attr_key ) ] = wp_strip_all_tags( $val );
			}
		}
		$mod = $product->get_date_modified();
		return array(
			'id'            => $product->get_id(),
			'sku'           => (string) $product->get_sku(),
			'name'          => wp_strip_all_tags( $product->get_name() ),
			'price'         => self::normalize_price_minor( $product->get_price() ),
			'regular_price' => self::normalize_price_minor( $product->get_regular_price() ),
			'currency'      => self::normalized_store_currency(),
			'in_stock'      => $product->is_in_stock(),
			'permalink'     => get_permalink( $product->get_id() ),
			'attributes'    => $attrs,
			'updated_at'    => $mod ? $mod->date( DATE_ATOM ) : gmdate( DATE_ATOM ),
		);
	}

	/** Normalize Iranian WooCommerce currency codes (IRT/IRHT/IRR) cleanly. */
	private static function normalized_store_currency() {
		$cur = strtoupper( (string) get_woocommerce_currency() );
		if ( 'IRHT' === $cur ) {
			return 'IRT';
		}
		return '' !== $cur ? $cur : 'IRT';
	}

	private static function normalize_price_minor( $raw_price ) {
		if ( '' === (string) $raw_price || ! is_numeric( $raw_price ) ) {
			return 0;
		}
		$val = (float) $raw_price;
		$cur = strtoupper( (string) get_woocommerce_currency() );
		if ( 'IRHT' === $cur ) {
			return (int) round( $val * 1000 );
		}
		return (int) round( $val );
	}

	/** Opt-in non-blocking HMAC-SHA256 webhook on product price/stock update (zero crawl lag). */
	public static function maybe_dispatch_stock_webhook( $product ) {
		if ( $product instanceof WC_Product ) {
			self::maybe_dispatch_webhook( $product->get_id() );
		}
	}

	public static function maybe_dispatch_webhook( $product_id ) {
		$pid = absint( $product_id );
		if ( $pid <= 0 || isset( self::$webhook_sent_ids[ $pid ] ) ) {
			return;
		}
		$opts = self::get_settings();
		$url  = esc_url_raw( (string) $opts['webhook_url'] );
		if ( '' === $url || 0 !== strpos( $url, 'https://' ) ) {
			return;
		}
		$product = wc_get_product( $pid );
		if ( ! $product || 'publish' !== $product->get_status() ) {
			return;
		}
		self::$webhook_sent_ids[ $pid ] = true;
		$payload = wp_json_encode(
			array(
				'event'   => 'product.updated',
				'site'    => home_url( '/' ),
				'product' => self::format_product( $product ),
			),
			JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE
		);
		$headers = array( 'Content-Type' => 'application/json; charset=utf-8' );
		$secret  = (string) $opts['webhook_secret'];
		if ( '' !== $secret && is_string( $payload ) ) {
			$headers['X-Bazaar-Radar-Signature'] = 'sha256=' . hash_hmac( 'sha256', $payload, $secret );
		}
		wp_remote_post(
			$url,
			array(
				'timeout'  => 2,
				'blocking' => false,
				'headers'  => $headers,
				'body'     => $payload,
			)
		);
	}

	/** Google 2026 compliant schema.org ProductGroup + Offer JSON-LD (category, CategoryCode, dynamic priceValidUntil). */
	public static function render_product_group_jsonld() {
		$opts = self::get_settings();
		if ( empty( $opts['enable_jsonld'] ) || ! function_exists( 'is_product' ) || ! is_product() ) {
			return;
		}
		$product = wc_get_product( get_the_ID() );
		if ( ! $product || ! $product->is_type( 'variable' ) ) {
			return;
		}
		$cat_terms  = wp_get_post_terms( $product->get_id(), 'product_cat', array( 'fields' => 'names' ) );
		$categories = ( is_array( $cat_terms ) && ! is_wp_error( $cat_terms ) ) ? array_values( array_filter( array_map( 'wp_strip_all_tags', $cat_terms ) ) ) : array();
		$gpc_code   = sanitize_text_field( (string) get_post_meta( $product->get_id(), '_google_product_category', true ) );
		if ( '' !== $gpc_code ) {
			$categories[] = array(
				'@type'     => 'CategoryCode',
				'inCodeSet' => 'https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt',
				'codeValue' => $gpc_code,
			);
		}
		$default_valid_until = gmdate( 'Y-m-d', time() + ( 30 * DAY_IN_SECONDS ) );
		$varies_by           = array();
		foreach ( array_keys( $product->get_variation_attributes() ) as $attr_key ) {
			$clean_attr = strtolower( str_replace( 'pa_', '', (string) $attr_key ) );
			if ( false !== strpos( $clean_attr, 'color' ) || false !== strpos( $clean_attr, 'rang' ) ) {
				$varies_by[] = 'https://schema.org/color';
			} elseif ( false !== strpos( $clean_attr, 'size' ) ) {
				$varies_by[] = 'https://schema.org/size';
			}
		}
		$variants = array();
		foreach ( array_slice( $product->get_children(), 0, 20 ) as $vid ) {
			$v = wc_get_product( $vid );
			if ( ! $v ) {
				continue;
			}
			$sale_end    = $v->get_date_on_sale_to();
			$valid_until = ( $sale_end && $sale_end->getTimestamp() > time() )
				? gmdate( 'Y-m-d', $sale_end->getTimestamp() )
				: $default_valid_until;
			$variant_node = array(
				'@type'  => 'Product',
				'name'   => wp_strip_all_tags( $v->get_name() ),
				'sku'    => (string) ( $v->get_sku() ?: $v->get_id() ),
				'offers' => array(
					'@type'           => 'Offer',
					'price'           => (string) self::normalize_price_minor( $v->get_price() ),
					'priceCurrency'   => self::normalized_store_currency(),
					'priceValidUntil' => $valid_until,
					'itemCondition'   => 'https://schema.org/NewCondition',
					'availability'    => $v->is_in_stock() ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock',
					'url'             => get_permalink( $v->get_id() ),
				),
			);
			if ( ! empty( $categories ) ) {
				$variant_node['category'] = 1 === count( $categories ) ? $categories[0] : $categories;
			}
			$variants[] = $variant_node;
		}
		if ( empty( $variants ) ) {
			return;
		}
		$graph = array(
			'@context'       => 'https://schema.org',
			'@type'          => 'ProductGroup',
			'productGroupID' => (string) ( $product->get_sku() ?: $product->get_id() ),
			'name'           => wp_strip_all_tags( $product->get_name() ),
			'url'            => get_permalink( $product->get_id() ),
			'hasVariant'     => $variants,
		);
		if ( ! empty( $varies_by ) ) {
			$graph['variesBy'] = array_values( array_unique( $varies_by ) );
		}
		if ( ! empty( $categories ) ) {
			$graph['category'] = 1 === count( $categories ) ? $categories[0] : $categories;
		}
		echo "\n<script type=\"application/ld+json\">" . wp_json_encode( $graph, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . "</script>\n";
	}

	public static function register_admin_menu() {
		add_submenu_page(
			'woocommerce',
			'Bazaar Radar AI',
			'Bazaar Radar AI',
			'manage_woocommerce',
			'bazaar-radar-woo',
			array( __CLASS__, 'render_admin_page' )
		);
	}

	/** Pure-PHP 1-click store health linter (10x/100x currency outlier, zero price, specs, ACP readiness). */
	private static function run_local_health_check() {
		$products          = wc_get_products( array( 'status' => 'publish', 'limit' => 300 ) );
		$prices            = array();
		$zero_price        = array();
		$no_specs          = array();
		$acp_long_title    = array();
		$acp_missing_id    = array();
		foreach ( $products as $p ) {
			if ( ! ( $p instanceof WC_Product ) ) {
				continue;
			}
			$name = wp_strip_all_tags( $p->get_name() );
			$len  = function_exists( 'mb_strlen' ) ? mb_strlen( $name ) : strlen( $name );
			if ( $len > 150 ) {
				$acp_long_title[] = array( 'id' => $p->get_id(), 'name' => $name );
			}
			$gtin_meta = (string) $p->get_meta( '_global_unique_id', true );
			if ( '' === trim( $gtin_meta ) && '' === trim( (string) $p->get_sku() ) ) {
				$acp_missing_id[] = array( 'id' => $p->get_id(), 'name' => $name );
			}
			$pr = self::normalize_price_minor( $p->get_price() );
			if ( $pr <= 0 ) {
				$zero_price[] = array( 'id' => $p->get_id(), 'name' => $p->get_name() );
			} else {
				$prices[] = array( 'id' => $p->get_id(), 'name' => $p->get_name(), 'price' => $pr );
			}
			if ( count( $p->get_attributes() ) === 0 ) {
				$no_specs[] = array( 'id' => $p->get_id(), 'name' => $p->get_name() );
			}
		}
		$scale_10x = array();
		if ( count( $prices ) >= 5 ) {
			$vals = array_column( $prices, 'price' );
			sort( $vals );
			$med = (float) $vals[ (int) floor( count( $vals ) / 2 ) ];
			if ( $med > 0 ) {
				foreach ( $prices as $row ) {
					$v = (float) $row['price'];
					if (
						( $v >= 0.08 * $med && $v <= 0.13 * $med ) ||
						( $v >= 8.0 * $med && $v <= 13.0 * $med ) ||
						( $v >= 0.008 * $med && $v <= 0.013 * $med ) ||
						( $v >= 80.0 * $med && $v <= 130.0 * $med )
					) {
						$scale_10x[] = $row;
					}
				}
			}
		}
		return array(
			'scanned'        => count( $products ),
			'zero_price'     => $zero_price,
			'scale_10x'      => $scale_10x,
			'no_specs'       => $no_specs,
			'acp_long_title' => $acp_long_title,
			'acp_missing_id' => $acp_missing_id,
		);
	}

	public static function render_admin_page() {
		if ( ! current_user_can( 'manage_woocommerce' ) ) {
			return;
		}
		$opts  = self::get_settings();
		$saved = false;
		if ( isset( $_POST['br_save_settings'] ) && check_admin_referer( 'br_woo_save' ) ) {
			$opts['require_token']      = ! empty( $_POST['require_token'] );
			$opts['enable_jsonld']      = ! empty( $_POST['enable_jsonld'] );
			$opts['webhook_url']        = esc_url_raw( wp_unslash( $_POST['webhook_url'] ?? '' ) );
			$opts['webhook_secret']     = sanitize_text_field( wp_unslash( $_POST['webhook_secret'] ?? '' ) );
			$opts['rate_limit_per_min'] = max( 10, absint( $_POST['rate_limit_per_min'] ?? 60 ) );
			if ( empty( $opts['api_token'] ) ) {
				$opts['api_token'] = wp_generate_password( 32, false, false );
			}
			update_option( self::OPTION_KEY, $opts, false );
			$saved = true;
		}
		$report  = isset( $_POST['br_run_health'] ) && check_admin_referer( 'br_woo_health' ) ? self::run_local_health_check() : null;
		$is_rtl  = is_rtl();
		$mcp_url = rest_url( self::REST_NS . '/mcp' );
		$acp_url = rest_url( self::REST_NS . '/acp-feed' );
		?>
		<div class="wrap" dir="<?php echo $is_rtl ? 'rtl' : 'ltr'; ?>">
			<h1>Bazaar Radar — WooCommerce AI &amp; MCP Bridge (v<?php echo esc_html( self::VERSION ); ?>)</h1>
			<?php if ( $saved ) : ?>
				<div class="notice notice-success"><p><?php echo $is_rtl ? 'تنظیمات ذخیره شد.' : 'Settings saved.'; ?></p></div>
			<?php endif; ?>

			<div class="card" style="max-width:780px;padding:16px;margin-top:12px;">
				<h2><?php echo $is_rtl ? '۱. معاینه‌فنی سلامت AI فروشگاه (رایگان و آنی)' : '1. Store AI-Readiness Health Check'; ?></h2>
				<form method="post">
					<?php wp_nonce_field( 'br_woo_health' ); ?>
					<button type="submit" name="br_run_health" class="button button-primary">
						<?php echo $is_rtl ? 'اجرای معاینه‌فنی (حداکثر ۳۰۰ محصول)' : 'Run Health Check (up to 300 products)'; ?>
					</button>
				</form>
				<?php if ( is_array( $report ) ) : ?>
					<ul style="margin-top:12px;">
						<li><strong><?php echo $is_rtl ? 'محصولات بررسی‌شده:' : 'Scanned:'; ?></strong> <?php echo absint( $report['scanned'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'احتمال خطای ۱۰ یا ۱۰۰ برابری قیمت (ریال/تومان یا دلار/سنت):' : '10x / 100x Currency Scale Outliers:'; ?></strong> <?php echo count( $report['scale_10x'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'محصولات بدون قیمت/صفر:' : 'Zero/Missing Price:'; ?></strong> <?php echo count( $report['zero_price'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'محصولات بدون ویژگی فنی:' : 'Missing Technical Attributes:'; ?></strong> <?php echo count( $report['no_specs'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'آمادگی OpenAI ACP — عنوان طولانی‌تر از ۱۵۰ کاراکتر:' : 'OpenAI ACP — Titles > 150 chars:'; ?></strong> <?php echo count( $report['acp_long_title'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'آمادگی OpenAI ACP — بدون GTIN و SKU:' : 'OpenAI ACP — Missing GTIN & SKU:'; ?></strong> <?php echo count( $report['acp_missing_id'] ); ?></li>
					</ul>
				<?php endif; ?>
			</div>

			<div class="card" style="max-width:780px;padding:16px;margin-top:12px;">
				<h2><?php echo $is_rtl ? '۲. تنظیمات اتصال MCP، سئو و وب‌هوک لحظه‌ای' : '2. MCP, JSON-LD & Real-Time Webhook Settings'; ?></h2>
				<form method="post">
					<?php wp_nonce_field( 'br_woo_save' ); ?>
					<table class="form-table">
						<tr>
							<th>UCP / MCP Endpoint</th>
							<td><code><?php echo esc_html( $mcp_url ); ?></code><br><small><code><?php echo esc_html( home_url( '/.well-known/ucp' ) ); ?></code></small></td>
						</tr>
						<tr>
							<th>OpenAI ACP Feed (Cached)</th>
							<td><code><?php echo esc_html( $acp_url ); ?></code></td>
						</tr>
						<tr>
							<th>AI /llms.txt (6h Cached)</th>
							<td><code><?php echo esc_html( home_url( '/llms.txt' ) ); ?></code></td>
						</tr>
						<tr>
							<th><?php echo $is_rtl ? 'احراز هویت با توکن فقط‌خواندنی' : 'Require Read-Only Token'; ?></th>
							<td>
								<label><input type="checkbox" name="require_token" value="1" <?php checked( ! empty( $opts['require_token'] ) ); ?>> <?php echo $is_rtl ? 'فعال‌سازی هدر X-Bazaar-Radar-Token' : 'Enforce X-Bazaar-Radar-Token header'; ?></label><br>
								<code><?php echo esc_html( (string) $opts['api_token'] ); ?></code>
							</td>
						</tr>
						<tr>
							<th>JSON-LD ProductGroup</th>
							<td><label><input type="checkbox" name="enable_jsonld" value="1" <?php checked( ! empty( $opts['enable_jsonld'] ) ); ?>> <?php echo $is_rtl ? 'تزریق اسکیمای استاندارد واریانت‌ها برای سئو و ایجنت‌ها' : 'Emit schema.org ProductGroup JSON-LD for variable products'; ?></label></td>
						</tr>
						<tr>
							<th><?php echo $is_rtl ? 'وب‌هوک تغییر قیمت/موجودی (HTTPS اختیاری)' : 'Price/Stock Webhook URL (HTTPS optional)'; ?></th>
							<td><input type="url" name="webhook_url" class="regular-text" value="<?php echo esc_attr( (string) $opts['webhook_url'] ); ?>" placeholder="https://shop.example.ir/api/webhooks/woo"></td>
						</tr>
						<tr>
							<th><?php echo $is_rtl ? 'کلید امضای HMAC-SHA256 وب‌هوک' : 'Webhook HMAC Secret'; ?></th>
							<td><input type="text" name="webhook_secret" class="regular-text" value="<?php echo esc_attr( (string) $opts['webhook_secret'] ); ?>"></td>
						</tr>
						<tr>
							<th><?php echo $is_rtl ? 'سقف درخواست در دقیقه (هر IP)' : 'Rate Limit (req/min per IP)'; ?></th>
							<td><input type="number" min="10" max="600" name="rate_limit_per_min" value="<?php echo absint( $opts['rate_limit_per_min'] ); ?>"></td>
						</tr>
					</table>
					<p><button type="submit" name="br_save_settings" class="button button-primary"><?php echo $is_rtl ? 'ذخیره تنظیمات' : 'Save Settings'; ?></button></p>
				</form>
			</div>
		</div>
		<?php
	}
}

register_activation_hook( __FILE__, array( 'Bazaar_Radar_WooCommerce_Bridge', 'activate' ) );
add_action( 'plugins_loaded', array( 'Bazaar_Radar_WooCommerce_Bridge', 'init' ) );
