<?php
define('ABSPATH', __DIR__);
function register_activation_hook() {}
function add_action() {}
function get_woocommerce_currency() { return $GLOBALS['currency']; }
function wc_get_price_decimals() { return 2; }
require __DIR__ . '/../bazaar-radar-woocommerce/bazaar-radar-woocommerce.php';

$price = new ReflectionMethod('Bazaar_Radar_WooCommerce_Bridge', 'normalize_price_minor');
if (PHP_VERSION_ID < 80100) {
    $price->setAccessible(true);
}
foreach ([['USD', '39.99', 39.99], ['EUR', '0.49', 0.49], ['IRHT', '2.5', 2500],
          ['IRT', '12000', 12000], ['IRR', '123456', 123456], ['USD', '', 0]] as $case) {
    [$currency, $input, $expected] = $case;
    $actual = $price->invoke(null, $input);
    if ($actual !== $expected) {
        throw new RuntimeException("$currency $input returned $actual, expected $expected");
    }
}
