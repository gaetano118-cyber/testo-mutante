<?php
/**
 * Plugin Name:       Testo Mutante
 * Description:       Messaggi e file cifrati da mandare ovunque (email, WhatsApp, qualsiasi chat). Pubblica la pagina Testo Mutante a un indirizzo dedicato, servita senza tema né altri plugin, e aggiunge lo shortcode [testo_mutante].
 * Version:           1.4.0
 * Author:            Gaetano Bonanno (ideazione) · Claude / Anthropic (sviluppo)
 * License:           MIT
 * Requires at least: 5.8
 * Requires PHP:      7.4
 */

if (!defined('ABSPATH')) {
	exit;
}

define('TM_VERSIONE', '1.4.0');
define('TM_FILE', __DIR__ . '/assets/testo_mutante.html');

// La stessa regola della pagina, mandata anche dal server: nessun collegamento possibile.
define('TM_CSP', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none'; frame-ancestors 'none'");

/* ------------------------------------------------------------------ indirizzo */

function tm_slug() {
	$s = sanitize_title(get_option('tm_slug', 'testo-mutante'));
	return $s !== '' ? $s : 'testo-mutante';
}

function tm_url() {
	if (get_option('permalink_structure')) {
		return home_url('/' . tm_slug() . '/');
	}
	return add_query_arg('tm_pagina', '1', home_url('/'));
}

function tm_regola() {
	add_rewrite_rule('^' . preg_quote(tm_slug(), '/') . '/?$', 'index.php?tm_pagina=1', 'top');
}

add_action('init', function () {
	tm_regola();
	if (get_option('tm_flush')) {
		flush_rewrite_rules(false);
		delete_option('tm_flush');
	}
});

add_filter('query_vars', function ($v) {
	$v[] = 'tm_pagina';
	return $v;
});

register_activation_hook(__FILE__, function () {
	tm_regola();
	flush_rewrite_rules(false);
});

register_deactivation_hook(__FILE__, function () {
	flush_rewrite_rules(false);
});

/* ------------------------------------------------- pagina servita "nuda" */

add_action('template_redirect', function () {
	if (!get_query_var('tm_pagina')) {
		return;
	}
	tm_servi(isset($_GET['scarica']));
}, 0);

function tm_servi($scarica) {
	if (!is_readable(TM_FILE)) {
		status_header(500);
		exit('Testo Mutante: file della pagina mancante.');
	}
	while (ob_get_level() > 0) {
		ob_end_clean();
	}
	status_header(200);
	nocache_headers();
	header('Content-Type: text/html; charset=utf-8');
	header('Content-Security-Policy: ' . TM_CSP);
	header('X-Content-Type-Options: nosniff');
	header('X-Frame-Options: DENY');
	header('Referrer-Policy: no-referrer');
	header('X-Robots-Tag: noindex, nofollow');
	header('Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()');
	if ($scarica) {
		header('Content-Disposition: attachment; filename="testo_mutante.html"');
	}
	header('Content-Length: ' . filesize(TM_FILE));
	readfile(TM_FILE);
	exit;
}

function tm_hash() {
	return is_readable(TM_FILE) ? hash_file('sha256', TM_FILE) : '';
}

/* ------------------------------------------------------------------ shortcode */

add_shortcode('testo_mutante', function ($a) {
	$a = shortcode_atts(array(
		'testo'       => 'Apri Testo Mutante',
		'descrizione' => 'si',
		'scarica'     => 'si',
		'hash'        => 'no',
	), $a, 'testo_mutante');

	$url = tm_url();
	ob_start(); ?>
<div class="tm-scheda">
	<div class="tm-titolo">🔐 Testo Mutante</div>
	<?php if ($a['descrizione'] === 'si') : ?>
	<p class="tm-desc">Cifra un messaggio o un file (anche diviso in parti) e mandalo dove vuoi: email, WhatsApp, qualsiasi chat.
	Chi riceve lo incolla e lo legge. Tutto avviene nel tuo browser: niente viene inviato a questo sito.
	Dopo 7 giorni i messaggi non si aprono più, da nessuno.</p>
	<?php endif; ?>
	<a class="tm-bottone" href="<?php echo esc_url($url); ?>" target="_blank" rel="noopener noreferrer"><?php echo esc_html($a['testo']); ?></a>
	<?php if ($a['scarica'] === 'si') : ?>
	<a class="tm-scarica" href="<?php echo esc_url(add_query_arg('scarica', '1', $url)); ?>" rel="nofollow noopener">Scarica la copia da usare offline</a>
	<?php endif; ?>
	<?php if ($a['hash'] === 'si') : ?>
	<div class="tm-hash">SHA-256: <code><?php echo esc_html(tm_hash()); ?></code></div>
	<?php endif; ?>
</div>
<style>
.tm-scheda{border:1px solid #2fa572;border-radius:12px;padding:18px 20px;margin:1.2em 0;background:rgba(47,165,114,.06);max-width:640px}
.tm-scheda .tm-titolo{font-size:1.3em;font-weight:700;margin-bottom:6px}
.tm-scheda .tm-desc{margin:0 0 14px;opacity:.9}
.tm-scheda .tm-bottone{display:inline-block;background:#2fa572;color:#fff!important;text-decoration:none!important;padding:10px 20px;border-radius:8px;font-weight:700}
.tm-scheda .tm-bottone:hover{filter:brightness(1.1)}
.tm-scheda .tm-scarica{display:inline-block;margin-left:14px;font-size:.9em}
.tm-scheda .tm-hash{margin-top:12px;font-size:.8em;word-break:break-all;opacity:.8}
</style>
<?php
	return ob_get_clean();
});

/* ------------------------------------------------------------- impostazioni */

add_action('admin_init', function () {
	register_setting('tm_opzioni', 'tm_slug', array(
		'type'              => 'string',
		'sanitize_callback' => 'sanitize_title',
		'default'           => 'testo-mutante',
	));
});

add_action('update_option_tm_slug', function () {
	update_option('tm_flush', 1);
});
add_action('add_option_tm_slug', function () {
	update_option('tm_flush', 1);
});

add_action('admin_menu', function () {
	add_options_page('Testo Mutante', 'Testo Mutante', 'manage_options', 'testo-mutante', 'tm_pagina_admin');
});

add_filter('plugin_action_links_' . plugin_basename(__FILE__), function ($l) {
	array_unshift($l, '<a href="' . esc_url(admin_url('options-general.php?page=testo-mutante')) . '">Impostazioni</a>');
	return $l;
});

function tm_pagina_admin() {
	if (!current_user_can('manage_options')) {
		return;
	}
	$url  = tm_url();
	$hash = tm_hash();
	?>
<div class="wrap">
	<h1>🔐 Testo Mutante <small style="font-weight:400">v<?php echo esc_html(TM_VERSIONE); ?></small></h1>
	<p>Ideazione: <strong>Gaetano Bonanno</strong> · Sviluppo con <strong>Claude (Anthropic)</strong> · Licenza MIT</p>

	<h2>La pagina</h2>
	<p>Indirizzo: <a href="<?php echo esc_url($url); ?>" target="_blank" rel="noopener noreferrer"><code><?php echo esc_html($url); ?></code></a></p>
	<p>È servita così com'è, <strong>senza tema e senza gli altri plugin</strong>, con una regola di sicurezza (CSP)
	che le impedisce di collegarsi a qualsiasi server: tutto avviene nel browser di chi la usa.</p>
	<p>SHA-256 del file: <code style="word-break:break-all"><?php echo esc_html($hash); ?></code><br>
	Pubblica questo hash <strong>anche altrove</strong> (GitHub, README): chi scarica la copia offline può controllare che nessuno l'abbia modificata.</p>

	<form method="post" action="options.php">
		<?php settings_fields('tm_opzioni'); ?>
		<table class="form-table" role="presentation">
			<tr>
				<th scope="row"><label for="tm_slug">Indirizzo della pagina</label></th>
				<td><code><?php echo esc_html(home_url('/')); ?></code>
					<input name="tm_slug" id="tm_slug" type="text" class="regular-text" value="<?php echo esc_attr(tm_slug()); ?>">
					<p class="description">Solo lettere minuscole, numeri e trattini. Non usare il nome di una pagina già esistente.</p></td>
			</tr>
		</table>
		<?php submit_button('Salva'); ?>
	</form>

	<h2>Shortcode</h2>
	<p><code>[testo_mutante]</code> mette nella pagina una scheda con il pulsante che apre Testo Mutante in una nuova scheda.</p>
	<p>Opzioni: <code>testo="Apri il cifratore"</code> · <code>descrizione="no"</code> · <code>scarica="no"</code> · <code>hash="si"</code></p>
	<p>Esempio: <code>[testo_mutante testo="Cifra un messaggio" hash="si"]</code></p>

	<h2>Da sapere</h2>
	<ul style="list-style:disc;margin-left:20px">
		<li><strong>Non incorporarla</strong> dentro una pagina del sito (div, iframe): tema e plugin girerebbero insieme a lei e potrebbero leggere il testo prima della cifratura. Per questo il plugin mette solo un pulsante.</li>
		<li>Usa il sito in <strong>HTTPS</strong>: serve anche ai pulsanti Copia/Incolla.</li>
		<li>Se usi un plugin di cache, escludi l'indirizzo della pagina dalla cache.</li>
		<li>Contatti e chiavi di chi usa la pagina restano nel suo browser, cifrati col suo PIN. Il browser li lega al dominio del sito: consiglia un PIN lungo.</li>
		<li>Chi controlla il sito potrebbe sostituire la pagina: per la massima fiducia c'è la copia offline con l'hash.</li>
	</ul>
</div>
	<?php
}
