<?php
/**
 * Plugin Name: Bazaar Radar — Agentic Commerce & AI-Readiness for WooCommerce
 * Plugin URI:  https://github.com/AvidGroup-Rep/bazaar-radar
 * Description: Exposes read-only Google UCP-over-MCP (/.well-known/ucp & /wp-json/bazaar-radar/v1/mcp), OpenAI/Stripe ACP (/acp-feed), cached /llms.txt (Transient + ETag/304), opt-in robots.txt AI crawler governance, 1-click SEO/GEO, GS1 GTIN & 10x/100x health linter, Google 2026 JSON-LD ProductGroup/Product with additionalProperty specs, and HMAC price-change webhooks.
 * Version:     0.7.0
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
	const VERSION        = '0.7.0';
	const OPTION_KEY     = 'bazaar_radar_woo_settings';
	const REST_NS        = 'bazaar-radar/v1';
	const LLMS_CACHE_KEY = 'br_llms_txt_v07';

	/** @var array<int, bool> */
	private static $webhook_sent_ids = array();

	public static function init() {
		add_action( 'before_woocommerce_init', array( __CLASS__, 'declare_hpos_compat' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'register_rest_routes' ) );
		add_action( 'parse_request', array( __CLASS__, 'serve_well_known_ucp' ) );
		add_action( 'admin_menu', array( __CLASS__, 'register_admin_menu' ) );
		add_action( 'wp_head', array( __CLASS__, 'render_product_group_jsonld' ), 25 );
		add_filter( 'robots_txt', array( __CLASS__, 'filter_robots_txt' ), 20, 2 );
		add_action( 'woocommerce_update_product', array( __CLASS__, 'maybe_dispatch_webhook' ), 20, 1 );
		add_action( 'woocommerce_product_set_stock', array( __CLASS__, 'maybe_dispatch_stock_webhook' ), 20, 1 );
		$feed_changes = array(
			'edited_product_cat', 'created_product_cat', 'delete_product_cat',
			'woocommerce_new_product', 'woocommerce_update_product',
			'woocommerce_delete_product', 'woocommerce_trash_product',
			'woocommerce_product_set_stock', 'woocommerce_variation_set_stock',
			'woocommerce_product_set_stock_status', 'woocommerce_variation_set_stock_status',
			'woocommerce_update_product_variation',
		);
		foreach ( $feed_changes as $hook ) {
			add_action( $hook, array( __CLASS__, 'flush_cached_feeds' ), 20, 0 );
		}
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
			'require_token'            => false,
			'api_token'                => '',
			'enable_jsonld'            => true,
			'enable_robots_governance' => false,
			'block_training_bots'      => true,
			'llms_summary'             => '',
			'llms_policy_urls'         => '',
			'webhook_url'              => '',
			'webhook_secret'           => '',
			'rate_limit_per_min'       => 60,
		);
		$saved = get_option( self::OPTION_KEY, array() );
		return is_array( $saved ) ? array_merge( $defaults, $saved ) : $defaults;
	}

	/** Invalidate every page size without enumerating transient keys. */
	public static function flush_cached_feeds() {
		delete_transient( self::LLMS_CACHE_KEY );
		update_option( 'br_acp_generation', wp_generate_uuid4(), false );
	}

	/** Opt-in robots.txt AI crawler governance: allow AI shopping search bots, optionally block training scrapers. */
	public static function filter_robots_txt( $output, $public ) {
		if ( ! $public ) {
			return $output;
		}
		$opts = self::get_settings();
		if ( empty( $opts['enable_robots_governance'] ) ) {
			return $output;
		}
		$rules = array(
			'',
			'# Bazaar Radar v0.7.0 — AI Search & Commerce Crawler Governance',
			'User-agent: OAI-SearchBot',
			'Allow: /',
			'',
			'User-agent: PerplexityBot',
			'Allow: /',
			'',
			'User-agent: Googlebot',
			'Allow: /',
		);
		if ( ! empty( $opts['block_training_bots'] ) ) {
			$rules[] = '';
			$rules[] = '# Block model-training-only crawlers while keeping AI shopping search open';
			foreach ( array( 'GPTBot', 'CCBot', 'ClaudeBot', 'Google-Extended' ) as $bot ) {
				$rules[] = 'User-agent: ' . $bot;
				$rules[] = 'Disallow: /';
				$rules[] = '';
			}
		}
		return rtrim( (string) $output ) . "\n" . implode( "\n", $rules ) . "\n";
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
		$cached = get_transient( self::LLMS_CACHE_KEY );
		if ( is_array( $cached ) && isset( $cached['etag'], $cached['body'] ) ) {
			$etag = (string) $cached['etag'];
			$body = (string) $cached['body'];
		} else {
			$opts  = self::get_settings();
			$name  = get_bloginfo( 'name' );
			$desc  = trim( (string) $opts['llms_summary'] );
			if ( '' === $desc ) {
				$desc = get_bloginfo( 'description' ) ?: 'Online storefront powered by WooCommerce.';
			}
			$home  = home_url( '/' );
			$lines = array(
				'# ' . $name,
				'',
				'> ' . $desc,
				'',
				'## Agent & Commerce Endpoints',
				'- [UCP Discovery Manifest](' . home_url( '/.well-known/ucp' ) . '): Machine-readable store capabilities and read-only MCP endpoint.',
				'- [OpenAI ACP Product Feed](' . rest_url( self::REST_NS . '/acp-feed' ) . '): Cached, paginated OpenAI/Stripe ACP 2026 product catalog feed.',
				'- [Catalog REST Feed](' . rest_url( self::REST_NS . '/catalog' ) . '): Paginated catalog with ETag/304 support.',
				'',
			);
			$policy_raw = trim( (string) $opts['llms_policy_urls'] );
			if ( '' !== $policy_raw ) {
				$policy_lines = preg_split( '/\r\n|\r|\n/', $policy_raw );
				if ( is_array( $policy_lines ) ) {
					$valid_policies = array();
					foreach ( $policy_lines as $pl ) {
						$pl = trim( $pl );
						if ( '' === $pl ) {
							continue;
						}
						if ( false !== strpos( $pl, '|' ) ) {
							$parts = explode( '|', $pl, 2 );
							$label = sanitize_text_field( trim( $parts[0] ) );
							$url   = esc_url_raw( trim( $parts[1] ) );
						} else {
							$url   = esc_url_raw( $pl );
							$label = $url;
						}
						if ( '' !== $url && ( 0 === strpos( $url, 'https://' ) || 0 === strpos( $url, 'http://' ) ) ) {
							$valid_policies[] = '- [' . $label . '](' . $url . ')';
						}
					}
					if ( ! empty( $valid_policies ) ) {
						$lines[] = '## Store Policies & Support';
						foreach ( $valid_policies as $vp ) {
							$lines[] = $vp;
						}
						$lines[] = '';
					}
				}
			}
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
				self::LLMS_CACHE_KEY,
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
			'llms_txt'             => home_url( '/llms.txt' ),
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
				'woocommerce/store-info',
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
		$generation = get_option( 'br_acp_generation', 'initial' );
		$cache_key = 'br_acp_feed_v06_' . $page . '_' . $per_page;
		$cached    = get_transient( $cache_key );

		if ( is_array( $cached ) && isset( $cached['etag'], $cached['payload'], $cached['generation'] ) && $cached['generation'] === $generation ) {
			$etag    = (string) $cached['etag'];
			$payload = $cached['payload'];
		} else {
			$raw_items = self::query_products( '', $per_page, $page );
			$currency  = self::normalized_store_currency();
			$seller    = get_bloginfo( 'name' );
			$country   = function_exists( 'wc_get_base_location' ) ? (string) ( wc_get_base_location()['country'] ?? 'US' ) : 'US';
			$acp_items = array();
			foreach ( $raw_items as $row ) {
				$title = isset( $row['name'] ) ? (string) $row['name'] : '';
				if ( function_exists( 'mb_substr' ) ) {
					$title = mb_substr( $title, 0, 150 );
				} else {
					$title = substr( $title, 0, 150 );
				}
				$rec = array(
					'item_id'                => (string) ( $row['id'] ?? '' ),
					'title'                  => $title,
					'url'                    => (string) ( $row['permalink'] ?? '' ),
					'seller_name'            => $seller,
					'price'                  => ( isset( $row['price'] ) ? $row['price'] : 0 ) . ' ' . $currency,
					'availability'           => ! empty( $row['in_stock'] ) ? 'in_stock' : 'out_of_stock',
					'product_category'       => (string) ( $row['category'] ?? 'general' ),
					'store_country'          => $country,
					'is_eligible_search'     => true,
					'listing_has_variations' => ! empty( $row['listing_has_variations'] ),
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
				if ( ! empty( $row['unit_measure'] ) ) {
					$rec['unit_pricing_measure'] = (string) $row['unit_measure'];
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
					'generation' => $generation,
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
								'inputSchema' => array(
									'type'       => 'object',
									'properties' => array(
										'search'   => array( 'type' => 'string' ),
										'per_page' => array( 'type' => 'integer', 'minimum' => 1, 'maximum' => 50 ),
										'page'     => array( 'type' => 'integer', 'minimum' => 1 ),
									),
								),
								'annotations' => array(
									'readOnlyHint'    => true,
									'destructiveHint' => false,
									'idempotentHint'  => true,
									'openWorldHint'   => false,
								),
							),
							array(
								'name'        => 'woocommerce/get-product',
								'description' => 'Get live price, stock, brand, GTIN, and attributes for a single product ID (read-only).',
								'inputSchema' => array(
									'type'       => 'object',
									'properties' => array(
										'id' => array( 'type' => 'integer', 'minimum' => 1 ),
									),
									'required'   => array( 'id' ),
								),
								'annotations' => array(
									'readOnlyHint'    => true,
									'destructiveHint' => false,
									'idempotentHint'  => true,
									'openWorldHint'   => false,
								),
							),
							array(
								'name'        => 'woocommerce/store-info',
								'description' => 'Get store metadata, currency, top categories, and UCP/ACP/llms.txt endpoints (read-only).',
								'inputSchema' => array(
									'type'       => 'object',
									'properties' => new stdClass(),
								),
								'annotations' => array(
									'readOnlyHint'    => true,
									'destructiveHint' => false,
									'idempotentHint'  => true,
									'openWorldHint'   => false,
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
			if ( 'woocommerce/store-info' === $tool ) {
				return new WP_REST_Response(
					array(
						'jsonrpc' => '2.0',
						'id'      => $rpc_id,
						'result'  => self::build_store_info(),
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

	/** @return array<string, mixed> */
	private static function build_store_info() {
		$terms = get_terms(
			array(
				'taxonomy'   => 'product_cat',
				'number'     => 15,
				'orderby'    => 'count',
				'order'      => 'DESC',
				'hide_empty' => true,
			)
		);
		$cats = array();
		if ( is_array( $terms ) ) {
			foreach ( $terms as $term ) {
				$link = get_term_link( $term );
				if ( ! is_wp_error( $link ) ) {
					$cats[] = array(
						'name'  => wp_strip_all_tags( $term->name ),
						'count' => (int) $term->count,
						'url'   => $link,
					);
				}
			}
		}
		return array(
			'name'           => get_bloginfo( 'name' ),
			'description'    => get_bloginfo( 'description' ),
			'site_url'       => home_url( '/' ),
			'currency'       => self::normalized_store_currency(),
			'plugin_version' => self::VERSION,
			'endpoints'      => array(
				'ucp'      => home_url( '/.well-known/ucp' ),
				'llms_txt' => home_url( '/llms.txt' ),
				'acp_feed' => rest_url( self::REST_NS . '/acp-feed' ),
				'catalog'  => rest_url( self::REST_NS . '/catalog' ),
				'mcp'      => rest_url( self::REST_NS . '/mcp' ),
			),
			'top_categories' => $cats,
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

	/** Extract product brand from product_brand taxonomy, pa_brand attribute, or _brand meta. */
	private static function extract_product_brand( WC_Product $product ) {
		$pid = $product->get_id();
		if ( taxonomy_exists( 'product_brand' ) ) {
			$brands = wp_get_post_terms( $pid, 'product_brand', array( 'fields' => 'names' ) );
			if ( is_array( $brands ) && ! is_wp_error( $brands ) && ! empty( $brands ) ) {
				return wp_strip_all_tags( (string) $brands[0] );
			}
		}
		$pa_brand = trim( wp_strip_all_tags( (string) $product->get_attribute( 'pa_brand' ) ) );
		if ( '' !== $pa_brand ) {
			return $pa_brand;
		}
		$attr_brand = trim( wp_strip_all_tags( (string) $product->get_attribute( 'brand' ) ) );
		if ( '' !== $attr_brand ) {
			return $attr_brand;
		}
		$meta_brand = trim( wp_strip_all_tags( (string) $product->get_meta( '_brand', true ) ) );
		return $meta_brand;
	}

	/** Extract GTIN / EAN / UPC from WooCommerce 9.2+ _global_unique_id or common meta keys. */
	private static function extract_product_gtin( WC_Product $product ) {
		foreach ( array( '_global_unique_id', '_gtin', '_ean', '_upc' ) as $key ) {
			$val = trim( sanitize_text_field( (string) $product->get_meta( $key, true ) ) );
			if ( '' !== $val ) {
				return $val;
			}
		}
		return '';
	}

	/** Validate GS1 Modulo-10 check digit and reject dummy zeros or internal store-scale prefixes (02/04/20-29). */
	public static function is_valid_global_gtin( $raw_code ) {
		$digit_map = array(
			'۰' => '0', '۱' => '1', '۲' => '2', '۳' => '3', '۴' => '4',
			'۵' => '5', '۶' => '6', '۷' => '7', '۸' => '8', '۹' => '9',
			'٠' => '0', '١' => '1', '٢' => '2', '٣' => '3', '٤' => '4',
			'٥' => '5', '٦' => '6', '٧' => '7', '٨' => '8', '٩' => '9',
		);
		$norm   = strtr( trim( (string) $raw_code ), $digit_map );
		$digits = preg_replace( '/[\s\-_]+/', '', $norm );
		if ( ! is_string( $digits ) || '' === $digits || ! ctype_digit( $digits ) ) {
			return false;
		}
		$len = strlen( $digits );
		if ( ! in_array( $len, array( 8, 12, 13, 14 ), true ) ) {
			return false;
		}
		if ( '' === ltrim( $digits, '0' ) ) {
			return false;
		}
		if ( in_array( $len, array( 12, 13, 14 ), true ) ) {
			$ean13 = ( 14 === $len && '0' === $digits[0] ) ? substr( $digits, 1 ) : str_pad( $digits, 13, '0', STR_PAD_LEFT );
			if ( 13 === strlen( $ean13 ) ) {
				$p2 = substr( $ean13, 0, 2 );
				if ( '02' === $p2 || '04' === $p2 || ( (int) $p2 >= 20 && (int) $p2 <= 29 ) ) {
					return false;
				}
			}
		}
		$sum = 0;
		for ( $i = $len - 2, $pos = 0; $i >= 0; $i--, $pos++ ) {
			$weight = ( 0 === ( $pos % 2 ) ) ? 3 : 1;
			$sum   += ( (int) $digits[ $i ] ) * $weight;
		}
		$expected = ( 10 - ( $sum % 10 ) ) % 10;
		return $expected === (int) $digits[ $len - 1 ];
	}

	/** Build Schema.org PropertyValue entries from already-loaded WooCommerce product attributes & weight. */
	private static function extract_additional_properties_jsonld( WC_Product $product ) {
		$props = array();
		$count = 0;
		foreach ( $product->get_attributes() as $attr_key => $attr_obj ) {
			if ( $count >= 20 ) {
				break;
			}
			$clean_key = strtolower( str_replace( 'pa_', '', (string) $attr_key ) );
			if ( in_array( $clean_key, array( 'brand', 'برند' ), true ) ) {
				continue;
			}
			$val = trim( wp_strip_all_tags( (string) $product->get_attribute( $attr_key ) ) );
			if ( '' === $val ) {
				continue;
			}
			$label = function_exists( 'wc_attribute_label' )
				? trim( wp_strip_all_tags( (string) wc_attribute_label( (string) $attr_key, $product ) ) )
				: $clean_key;
			if ( '' === $label ) {
				$label = $clean_key;
			}
			$props[] = array(
				'@type' => 'PropertyValue',
				'name'  => $label,
				'value' => $val,
			);
			$count++;
		}
		$weight = $product->get_weight();
		if ( '' !== (string) $weight && is_numeric( $weight ) && (float) $weight > 0 ) {
			$props[] = array(
				'@type'    => 'PropertyValue',
				'name'     => 'weight',
				'value'    => (string) $weight,
				'unitText' => (string) get_option( 'woocommerce_weight_unit', 'kg' ),
			);
		}
		return $props;
	}

	/** Extract unit-price measure (weight/volume) if configured on the product. */
	private static function extract_unit_measure( WC_Product $product ) {
		$weight = $product->get_weight();
		if ( '' !== (string) $weight && is_numeric( $weight ) && (float) $weight > 0 ) {
			$unit = (string) get_option( 'woocommerce_weight_unit', 'kg' );
			return $weight . ' ' . $unit;
		}
		foreach ( array( 'pa_volume', 'pa_weight', 'volume', 'weight' ) as $attr ) {
			$val = trim( wp_strip_all_tags( (string) $product->get_attribute( $attr ) ) );
			if ( '' !== $val ) {
				return $val;
			}
		}
		return '';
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
		$cat_terms = wp_get_post_terms( $product->get_id(), 'product_cat', array( 'fields' => 'names' ) );
		$category  = ( is_array( $cat_terms ) && ! is_wp_error( $cat_terms ) && ! empty( $cat_terms ) )
			? wp_strip_all_tags( (string) $cat_terms[0] )
			: 'general';
		$img_id    = $product->get_image_id();
		$img_url   = $img_id ? (string) wp_get_attachment_image_url( $img_id, 'full' ) : '';
		$desc_txt  = trim( wp_strip_all_tags( $product->get_short_description() . ' ' . $product->get_description() ) );
		$desc_cnt  = '' === $desc_txt ? 0 : count( preg_split( '/\s+/u', $desc_txt ) );
		$mod       = $product->get_date_modified();
		return array(
			'id'                      => $product->get_id(),
			'sku'                     => (string) $product->get_sku(),
			'gtin'                    => self::extract_product_gtin( $product ),
			'brand'                   => self::extract_product_brand( $product ),
			'name'                    => wp_strip_all_tags( $product->get_name() ),
			'category'                => $category,
			'price'                   => self::normalize_price_minor( $product->get_price() ),
			'regular_price'           => self::normalize_price_minor( $product->get_regular_price() ),
			'currency'                => self::normalized_store_currency(),
			'in_stock'                => $product->is_in_stock(),
			'listing_has_variations'  => $product->is_type( 'variable' ),
			'image_url'               => $img_url,
			'permalink'               => get_permalink( $product->get_id() ),
			'unit_measure'            => self::extract_unit_measure( $product ),
			'short_description_words' => $desc_cnt,
			'attributes'              => $attrs,
			'updated_at'              => $mod ? $mod->date( DATE_ATOM ) : gmdate( DATE_ATOM ),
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
		// Feed and JSON-LD prices are expressed in the displayed currency.
		$precision = in_array( $cur, array( 'IRR', 'IRT' ), true ) ? 0 : wc_get_price_decimals();
		$amount    = round( $val, $precision );
		return floor( $amount ) === $amount ? (int) $amount : $amount;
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

	/** Google 2026 compliant schema.org ProductGroup (variable) & Product (simple) JSON-LD with brand, GTIN, CategoryCode & dynamic priceValidUntil. */
	public static function render_product_group_jsonld() {
		$opts = self::get_settings();
		if ( empty( $opts['enable_jsonld'] ) || ! function_exists( 'is_product' ) || ! is_product() ) {
			return;
		}
		$product = wc_get_product( get_the_ID() );
		if ( ! $product ) {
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
		$brand               = self::extract_product_brand( $product );
		$gtin                = self::extract_product_gtin( $product );
		$gtin_valid          = ( '' !== $gtin && self::is_valid_global_gtin( $gtin ) );
		$add_props           = self::extract_additional_properties_jsonld( $product );
		$default_valid_until = gmdate( 'Y-m-d', time() + ( 30 * DAY_IN_SECONDS ) );

		if ( ! $product->is_type( 'variable' ) ) {
			$sale_end    = $product->get_date_on_sale_to();
			$valid_until = ( $sale_end && $sale_end->getTimestamp() > time() )
				? gmdate( 'Y-m-d', $sale_end->getTimestamp() )
				: $default_valid_until;
			$node = array(
				'@context' => 'https://schema.org',
				'@type'    => 'Product',
				'name'     => wp_strip_all_tags( $product->get_name() ),
				'sku'      => (string) ( $product->get_sku() ?: $product->get_id() ),
				'url'      => get_permalink( $product->get_id() ),
				'offers'   => array(
					'@type'           => 'Offer',
					'price'           => (string) self::normalize_price_minor( $product->get_price() ),
					'priceCurrency'   => self::normalized_store_currency(),
					'priceValidUntil' => $valid_until,
					'itemCondition'   => 'https://schema.org/NewCondition',
					'availability'    => $product->is_in_stock() ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock',
					'url'             => get_permalink( $product->get_id() ),
				),
			);
			if ( '' !== $brand ) {
				$node['brand'] = array( '@type' => 'Brand', 'name' => $brand );
			}
			if ( $gtin_valid ) {
				$node['gtin'] = $gtin;
			}
			if ( ! empty( $categories ) ) {
				$node['category'] = 1 === count( $categories ) ? $categories[0] : $categories;
			}
			if ( ! empty( $add_props ) ) {
				$node['additionalProperty'] = $add_props;
			}
			echo "\n<script type=\"application/ld+json\">" . wp_json_encode( $node, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . "</script>\n";
			return;
		}

		$varies_by = array();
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
			$v_gtin       = self::extract_product_gtin( $v ) ?: $gtin;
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
			if ( '' !== $brand ) {
				$variant_node['brand'] = array( '@type' => 'Brand', 'name' => $brand );
			}
			if ( '' !== $v_gtin && self::is_valid_global_gtin( $v_gtin ) ) {
				$variant_node['gtin'] = $v_gtin;
			}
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
		if ( '' !== $brand ) {
			$graph['brand'] = array( '@type' => 'Brand', 'name' => $brand );
		}
		if ( ! empty( $varies_by ) ) {
			$graph['variesBy'] = array_values( array_unique( $varies_by ) );
		}
		if ( ! empty( $categories ) ) {
			$graph['category'] = 1 === count( $categories ) ? $categories[0] : $categories;
		}
		if ( ! empty( $add_props ) ) {
			$graph['additionalProperty'] = $add_props;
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

	/** Tokenize product title for deterministic cannibalization Jaccard check. */
	private static function title_tokens( $title ) {
		$lower  = function_exists( 'mb_strtolower' ) ? mb_strtolower( (string) $title, 'UTF-8' ) : strtolower( (string) $title );
		$clean  = preg_replace( '/[^\p{L}\p{N}\s]+/u', ' ', $lower );
		$parts  = preg_split( '/\s+/u', trim( (string) $clean ) );
		$tokens = array();
		if ( is_array( $parts ) ) {
			foreach ( $parts as $tok ) {
				if ( strlen( $tok ) >= 2 ) {
					$tokens[ $tok ] = true;
				}
			}
		}
		return array_keys( $tokens );
	}

	/** Pure-PHP 1-click store health, ACP & SEO/GEO audit (10x/100x currency, specs, GEO score, OOS equity, cannibalization, unit-price). */
	private static function run_local_health_check() {
		$opts              = self::get_settings();
		$products          = wc_get_products( array( 'status' => 'publish', 'limit' => 300 ) );
		$prices            = array();
		$zero_price        = array();
		$no_specs          = array();
		$acp_long_title    = array();
		$acp_missing_id    = array();
		$invalid_gtin      = array();
		$missing_brand     = array();
		$oos_products      = array();
		$missing_unit_spec = array();
		$title_index       = array();
		$geo_score_sum     = 0;

		foreach ( $products as $p ) {
			if ( ! ( $p instanceof WC_Product ) ) {
				continue;
			}
			$pid   = $p->get_id();
			$name  = wp_strip_all_tags( $p->get_name() );
			$len   = function_exists( 'mb_strlen' ) ? mb_strlen( $name ) : strlen( $name );
			$brand = self::extract_product_brand( $p );
			$gtin  = self::extract_product_gtin( $p );
			$sku   = trim( (string) $p->get_sku() );
			$attrs = count( $p->get_attributes() );
			$unit  = self::extract_unit_measure( $p );
			$desc  = trim( wp_strip_all_tags( $p->get_short_description() . ' ' . $p->get_description() ) );
			$words = '' === $desc ? 0 : count( preg_split( '/\s+/u', $desc ) );

			// Deterministic GEO Readiness Score (0-100) per product
			$geo = 0;
			if ( ! empty( $opts['enable_jsonld'] ) ) {
				$geo += 25;
			}
			if ( '' !== $brand ) {
				$geo += 15;
			} else {
				$missing_brand[] = array( 'id' => $pid, 'name' => $name );
			}
			if ( '' !== $gtin && ! self::is_valid_global_gtin( $gtin ) ) {
				$invalid_gtin[] = array( 'id' => $pid, 'name' => $name . ' (' . $gtin . ')' );
			}
			if ( '' !== $gtin || '' !== $sku ) {
				$geo += 15;
			} else {
				$acp_missing_id[] = array( 'id' => $pid, 'name' => $name );
			}
			if ( $attrs >= 2 ) {
				$geo += 20;
			} elseif ( 1 === $attrs ) {
				$geo += 10;
			} else {
				$no_specs[] = array( 'id' => $pid, 'name' => $name );
			}
			if ( $p->get_image_id() ) {
				$geo += 10;
			}
			if ( $words >= 30 ) {
				$geo += 15;
			} elseif ( $words >= 10 ) {
				$geo += 7;
			}
			$geo_score_sum += $geo;

			if ( $len > 150 ) {
				$acp_long_title[] = array( 'id' => $pid, 'name' => $name );
			}
			if ( ! $p->is_in_stock() ) {
				$oos_products[] = array( 'id' => $pid, 'name' => $name );
			}
			if ( '' === $unit ) {
				$missing_unit_spec[] = array( 'id' => $pid, 'name' => $name );
			}
			$pr = self::normalize_price_minor( $p->get_price() );
			if ( $pr <= 0 ) {
				$zero_price[] = array( 'id' => $pid, 'name' => $name );
			} else {
				$prices[] = array( 'id' => $pid, 'name' => $name, 'price' => $pr );
			}

			$toks = self::title_tokens( $name );
			if ( count( $toks ) >= 3 ) {
				$title_index[] = array( 'id' => $pid, 'name' => $name, 'tokens' => $toks );
			}
		}

		// 10x / 100x currency scale outlier detection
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

		// Deterministic Title Cannibalization Detector (Jaccard >= 0.80, capped at 25 pairs)
		$cannibalization = array();
		$n_titles        = count( $title_index );
		for ( $i = 0; $i < $n_titles && count( $cannibalization ) < 25; $i++ ) {
			$a = $title_index[ $i ]['tokens'];
			for ( $j = $i + 1; $j < $n_titles && count( $cannibalization ) < 25; $j++ ) {
				$b     = $title_index[ $j ]['tokens'];
				$inter = count( array_intersect( $a, $b ) );
				if ( 0 === $inter ) {
					continue;
				}
				$union = count( $a ) + count( $b ) - $inter;
				if ( $union > 0 && ( $inter / $union ) >= 0.80 ) {
					$cannibalization[] = array(
						'id'     => $title_index[ $i ]['id'],
						'name'   => $title_index[ $i ]['name'],
						'other'  => $title_index[ $j ]['name'],
						'other_id' => $title_index[ $j ]['id'],
					);
				}
			}
		}

		$scanned = count( $products );
		return array(
			'scanned'           => $scanned,
			'avg_geo_score'     => $scanned > 0 ? (int) round( $geo_score_sum / $scanned ) : 0,
			'zero_price'        => $zero_price,
			'scale_10x'         => $scale_10x,
			'no_specs'          => $no_specs,
			'acp_long_title'    => $acp_long_title,
			'acp_missing_id'    => $acp_missing_id,
			'invalid_gtin'      => $invalid_gtin,
			'missing_brand'     => $missing_brand,
			'oos_products'      => $oos_products,
			'cannibalization'   => $cannibalization,
			'missing_unit_spec' => $missing_unit_spec,
		);
	}

	/** Render up to 10 clickable product edit links for an issue list in Admin. */
	private static function render_issue_links( $items ) {
		if ( empty( $items ) ) {
			return;
		}
		echo '<div style="margin:4px 0 8px 12px;font-size:12px;">';
		$shown = 0;
		foreach ( $items as $row ) {
			if ( $shown >= 10 ) {
				echo '<span>…</span>';
				break;
			}
			$edit = get_edit_post_link( absint( $row['id'] ) );
			$lbl  = esc_html( (string) $row['name'] );
			if ( $edit ) {
				echo '<a href="' . esc_url( $edit ) . '" target="_blank" rel="noopener">#' . absint( $row['id'] ) . ' ' . $lbl . '</a>';
			} else {
				echo '#' . absint( $row['id'] ) . ' ' . $lbl;
			}
			if ( isset( $row['other'] ) ) {
				echo ' &harr; ' . esc_html( (string) $row['other'] );
			}
			echo '<br>';
			$shown++;
		}
		echo '</div>';
	}

	public static function render_admin_page() {
		if ( ! current_user_can( 'manage_woocommerce' ) ) {
			return;
		}
		$opts    = self::get_settings();
		$saved   = false;
		$flushed = false;
		if ( isset( $_POST['br_flush_cache'] ) && check_admin_referer( 'br_woo_flush' ) ) {
			self::flush_cached_feeds();
			$flushed = true;
		}
		if ( isset( $_POST['br_save_settings'] ) && check_admin_referer( 'br_woo_save' ) ) {
			$opts['require_token']            = ! empty( $_POST['require_token'] );
			$opts['enable_jsonld']            = ! empty( $_POST['enable_jsonld'] );
			$opts['enable_robots_governance'] = ! empty( $_POST['enable_robots_governance'] );
			$opts['block_training_bots']      = ! empty( $_POST['block_training_bots'] );
			$opts['llms_summary']             = sanitize_textarea_field( wp_unslash( $_POST['llms_summary'] ?? '' ) );
			$opts['llms_policy_urls']         = sanitize_textarea_field( wp_unslash( $_POST['llms_policy_urls'] ?? '' ) );
			$opts['webhook_url']              = esc_url_raw( wp_unslash( $_POST['webhook_url'] ?? '' ) );
			$opts['webhook_secret']           = sanitize_text_field( wp_unslash( $_POST['webhook_secret'] ?? '' ) );
			$opts['rate_limit_per_min']       = max( 10, absint( $_POST['rate_limit_per_min'] ?? 60 ) );
			if ( empty( $opts['api_token'] ) ) {
				$opts['api_token'] = wp_generate_password( 32, false, false );
			}
			update_option( self::OPTION_KEY, $opts, false );
			self::flush_cached_feeds();
			$saved = true;
		}
		$report  = isset( $_POST['br_run_health'] ) && check_admin_referer( 'br_woo_health' ) ? self::run_local_health_check() : null;
		$is_rtl  = is_rtl();
		$mcp_url = rest_url( self::REST_NS . '/mcp' );
		$acp_url = rest_url( self::REST_NS . '/acp-feed' );
		?>
		<div class="wrap" dir="<?php echo $is_rtl ? 'rtl' : 'ltr'; ?>">
			<h1>Bazaar Radar — WooCommerce AI, MCP &amp; SEO/GEO Bridge (v<?php echo esc_html( self::VERSION ); ?>)</h1>
			<?php if ( $saved ) : ?>
				<div class="notice notice-success"><p><?php echo $is_rtl ? 'تنظیمات ذخیره شد و کش /llms.txt و /acp-feed تازه‌سازی شد.' : 'Settings saved and /llms.txt + /acp-feed caches refreshed.'; ?></p></div>
			<?php endif; ?>
			<?php if ( $flushed ) : ?>
				<div class="notice notice-info"><p><?php echo $is_rtl ? 'کش /llms.txt و /acp-feed پاک‌سازی شد.' : '/llms.txt and /acp-feed caches cleared.'; ?></p></div>
			<?php endif; ?>

			<div class="card" style="max-width:820px;padding:16px;margin-top:12px;">
				<h2><?php echo $is_rtl ? '۱. معاینه‌فنی سلامت AI، سئو و GEO فروشگاه (رایگان و آنی)' : '1. Store AI-Readiness, ACP & SEO/GEO Health Check'; ?></h2>
				<div style="display:flex;gap:8px;flex-wrap:wrap;">
					<form method="post">
						<?php wp_nonce_field( 'br_woo_health' ); ?>
						<button type="submit" name="br_run_health" class="button button-primary">
							<?php echo $is_rtl ? 'اجرای معاینه‌فنی (حداکثر ۳۰۰ محصول)' : 'Run Health & GEO Check (up to 300 products)'; ?>
						</button>
					</form>
					<form method="post">
						<?php wp_nonce_field( 'br_woo_flush' ); ?>
						<button type="submit" name="br_flush_cache" class="button">
							<?php echo $is_rtl ? 'پاک‌سازی کش /llms.txt و /acp-feed' : 'Flush /llms.txt & /acp-feed Cache'; ?>
						</button>
					</form>
				</div>
				<?php if ( is_array( $report ) ) : ?>
					<p style="margin-top:14px;font-size:15px;">
						<strong><?php echo $is_rtl ? 'میانگین امتیاز آمادگی استناد AI (GEO):' : 'Average AI Citation Readiness (GEO Score):'; ?></strong>
						<code><?php echo absint( $report['avg_geo_score'] ); ?> / 100</code>
						(<?php echo $is_rtl ? 'محصولات بررسی‌شده:' : 'Scanned:'; ?> <?php echo absint( $report['scanned'] ); ?>)
					</p>
					<ul style="margin-top:8px;">
						<li><strong><?php echo $is_rtl ? 'احتمال خطای ۱۰ یا ۱۰۰ برابری قیمت (ریال/تومان یا دلار/سنت):' : '10x / 100x Currency Scale Outliers:'; ?></strong> <?php echo count( $report['scale_10x'] ); ?><?php self::render_issue_links( $report['scale_10x'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'محصولات بدون قیمت/صفر:' : 'Zero/Missing Price:'; ?></strong> <?php echo count( $report['zero_price'] ); ?><?php self::render_issue_links( $report['zero_price'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'محصولات بدون ویژگی فنی:' : 'Missing Technical Attributes:'; ?></strong> <?php echo count( $report['no_specs'] ); ?><?php self::render_issue_links( $report['no_specs'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'محصولات بدون برند (brand):' : 'Missing Brand:'; ?></strong> <?php echo count( $report['missing_brand'] ); ?><?php self::render_issue_links( $report['missing_brand'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'آمادگی OpenAI ACP — عنوان طولانی‌تر از ۱۵۰ کاراکتر:' : 'OpenAI ACP — Titles > 150 chars:'; ?></strong> <?php echo count( $report['acp_long_title'] ); ?><?php self::render_issue_links( $report['acp_long_title'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'آمادگی OpenAI ACP — بدون GTIN و SKU:' : 'OpenAI ACP — Missing GTIN & SKU:'; ?></strong> <?php echo count( $report['acp_missing_id'] ); ?><?php self::render_issue_links( $report['acp_missing_id'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'بارکد GTIN نامعتبر یا داخلی/ترازویی (GS1 Modulo-10):' : 'Invalid or In-Store Scale GTIN (GS1 Modulo-10):'; ?></strong> <?php echo count( $report['invalid_gtin'] ); ?><?php self::render_issue_links( $report['invalid_gtin'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'هم‌نوع‌خواری احتمالی عنوان (Cannibalization):' : 'Potential Title Cannibalization Pairs:'; ?></strong> <?php echo count( $report['cannibalization'] ); ?><?php self::render_issue_links( $report['cannibalization'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'محصولات ناموجودِ منتشرشده (حفظ اعتبار OOS با HTTP 200):' : 'Published Out-of-Stock Products (OOS Equity preserved):'; ?></strong> <?php echo count( $report['oos_products'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'فاقد وزن/حجم (آمادگی قیمت واحد / Shrinkflation):' : 'Missing Weight/Volume (Unit-Price Readiness):'; ?></strong> <?php echo count( $report['missing_unit_spec'] ); ?></li>
						<li><strong><?php echo $is_rtl ? 'حاکمیت ربات‌های AI در robots.txt:' : 'robots.txt AI Crawler Governance:'; ?></strong>
							<?php echo ! empty( $opts['enable_robots_governance'] ) ? ( $is_rtl ? 'فعال (جستجوی AI باز)' : 'Active (AI search allowed)' ) : ( $is_rtl ? 'غیرفعال (اختیاری)' : 'Off (opt-in below)' ); ?>
						</li>
					</ul>
				<?php endif; ?>
			</div>

			<div class="card" style="max-width:820px;padding:16px;margin-top:12px;">
				<h2><?php echo $is_rtl ? '۲. تنظیمات اتصال MCP، سئو/GEO، /llms.txt و وب‌هوک لحظه‌ای' : '2. MCP, SEO/GEO, /llms.txt & Real-Time Webhook Settings'; ?></h2>
				<form method="post">
					<?php wp_nonce_field( 'br_woo_save' ); ?>
					<table class="form-table">
						<tr>
							<th>UCP / MCP Endpoint</th>
							<td><code><?php echo esc_html( $mcp_url ); ?></code><br><small><code><?php echo esc_html( home_url( '/.well-known/ucp' ) ); ?></code></small></td>
						</tr>
						<tr>
							<th>OpenAI ACP Feed (5m Cached)</th>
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
							<th>JSON-LD Product &amp; ProductGroup</th>
							<td><label><input type="checkbox" name="enable_jsonld" value="1" <?php checked( ! empty( $opts['enable_jsonld'] ) ); ?>> <?php echo $is_rtl ? 'تزریق اسکیمای استاندارد گوگل ۲۰۲۶ (برند، GTIN معتبر GS1، ویژگی‌های additionalProperty، priceValidUntil و واریانت‌ها)' : 'Emit Google 2026 schema.org Product & ProductGroup JSON-LD (brand, GS1-validated GTIN, additionalProperty specs, priceValidUntil)'; ?></label></td>
						</tr>
						<tr>
							<th><?php echo $is_rtl ? 'حاکمیت ربات‌های AI در robots.txt' : 'robots.txt AI Crawler Governance'; ?></th>
							<td>
								<label><input type="checkbox" name="enable_robots_governance" value="1" <?php checked( ! empty( $opts['enable_robots_governance'] ) ); ?>> <?php echo $is_rtl ? 'مجاز کردن ربات‌های جستجوی خرید (OAI-SearchBot، PerplexityBot، Googlebot)' : 'Explicitly allow AI search/shopping bots (OAI-SearchBot, PerplexityBot, Googlebot)'; ?></label><br>
								<label><input type="checkbox" name="block_training_bots" value="1" <?php checked( ! empty( $opts['block_training_bots'] ) ); ?>> <?php echo $is_rtl ? 'مسدود کردن خزنده‌های صرفاً آموزش مدل (GPTBot، CCBot، ClaudeBot، Google-Extended)' : 'Block training-only scrapers (GPTBot, CCBot, ClaudeBot, Google-Extended)'; ?></label>
							</td>
						</tr>
						<tr>
							<th><?php echo $is_rtl ? 'معرفی کوتاه فروشگاه در /llms.txt' : '/llms.txt Store Summary (optional)'; ?></th>
							<td><textarea name="llms_summary" rows="2" class="large-text" placeholder="<?php echo esc_attr( get_bloginfo( 'description' ) ); ?>"><?php echo esc_textarea( (string) $opts['llms_summary'] ); ?></textarea></td>
						</tr>
						<tr>
							<th><?php echo $is_rtl ? 'لینک‌های سیاست ارسال/مرجوعی در /llms.txt' : '/llms.txt Policy Links (Label|URL per line)'; ?></th>
							<td><textarea name="llms_policy_urls" rows="3" class="large-text" placeholder="Shipping Policy|https://example.com/shipping&#10;Returns|https://example.com/returns"><?php echo esc_textarea( (string) $opts['llms_policy_urls'] ); ?></textarea></td>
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
