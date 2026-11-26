<?php
if (!defined('WP_UNINSTALL_PLUGIN')) {
	exit;
}
delete_option('tm_slug');
delete_option('tm_flush');
