<?php
/*
 * Step-by-step guides: a timeline from landlord sign-up to the first rent
 * payment, each step with its how-to videos. The video links are set in
 * config.php ('videos'); the wording lives here.
 */
$config = require __DIR__ . '/config.php';
require __DIR__ . '/lib/helpers.php';

if (!empty($config['staging'])) {
    header('X-Robots-Tag: noindex, nofollow');
}

$appUrl = rtrim($config['app_url'], '/');
$signup = $appUrl . '/signup';
$login  = $appUrl . '/login';
$ussd   = $config['ussd_code'];
$year   = date('Y');
$videos = $config['videos'] ?? [];

// [key, icon, title, text, takeaways]
$steps = [
    ['signup', 'user', 'Sign Up',
        'Create your landlord account on the website with your name, business and phone number. Confirm your email and your free trial starts straight away.',
        ['No card required', 'Sign in on the web or in the Android app']],
    ['estate', 'building', 'Add Your Estate',
        'Give your estate or property a name and location. Group your properties the way you already think about them.',
        ['As many estates as you manage', 'Each one with its own results']],
    ['units', 'squares', 'Add Units',
        'Add each house, apartment, room or shop with its rent. Units stay vacant until a lease starts.',
        ['Vacant, occupied or in maintenance', 'Occupancy updates itself']],
    ['tenant', 'user-plus', 'Add a Tenant',
        'Capture the tenant’s name, phone number and ID. The phone number is how they get alerts and sign in to the tenant portal and app.',
        ['Individuals or companies', 'ID documents and emergency contacts']],
    ['lease', 'pen', 'Start a Lease',
        'Choose the unit and the tenant, then set the rent, billing cycle and deposit. The unit is marked occupied as soon as you save.',
        ['Daily to yearly billing cycles', 'Print the agreement from your own template']],
    ['invoices', 'document', 'Invoices Raise Themselves',
        'The deposit and first rent invoices are created with the lease. Every rent invoice after that goes out on schedule, and you can add one-off bills such as water.',
        ['SMS alert to the tenant for each invoice', 'Reminders before and after the due date']],
    ['tenant-pay', 'banknotes', 'Receive the First Payment',
        'The tenant pays by MTN MoMo or Airtel Money in the Primora app, the tenant portal or by dialling ' . $ussd . '. The payment is matched to their invoices and receipted automatically.',
        ['Once collections are switched on for your account', 'Cash or bank payments can be recorded by hand']],
];

// [key, icon, title, text]
$more = [
    ['subscription', 'repeat', 'Pay for Your Plan', 'Renew your Primora subscription by mobile money when the trial ends.'],
    ['cash', 'document', 'Record a Cash Payment', 'Record rent paid in cash or by bank and send the tenant a receipt.'],
    ['tenant-signin', 'lock', 'Tenant Sign-In', 'How tenants sign in with a one-time SMS code. No password to forget.'],
    ['tenant-bills', 'device', 'Tenant Views Bills', 'What tenants see: their invoices, balance, receipts and deposit.'],
    ['issue', 'wrench', 'Report an Issue', 'A tenant reports a problem with a photo, and you reply from your account.'],
];

// Video buttons for one topic: "Computer" and "Phone", each only when its link is set.
function video_buttons(array $videos, string $key, string $title): string
{
    $kinds = ['computer' => ['computer', 'On a computer', 'wide'], 'phone' => ['device', 'On a phone', 'tall']];
    $html = '';
    foreach ($kinds as $kind => [$iconName, $label, $shape]) {
        $link = video_link($videos[$key][$kind] ?? '');
        if (!$link) {
            continue;
        }
        $html .= '<a class="vid-btn" href="' . e($link['open']) . '" target="_blank" rel="noopener"'
            . ($link['embed'] ? ' data-embed="' . e($link['embed']) . '"' : '')
            . ' data-shape="' . $shape . '" data-title="' . e($title . ' · ' . $label) . '">'
            . '<span class="vid-play">' . icon('play') . '</span>'
            . '<span class="vid-label"><small>Watch</small><span class="vid-kind">' . icon($iconName) . e($label) . '</span></span></a>';
    }

    return $html !== ''
        ? '<div class="vid-btns">' . $html . '</div>'
        : '<p class="vid-soon">Video coming soon</p>';
}

// The small animated drawing beside each timeline step. Final state is the
// resting state, so it still reads with animations off.
function step_visual(string $key): string
{
    $svg = [
        'signup' => '
            <rect x="56" y="14" width="128" height="132" rx="14" class="v-card"/>
            <path d="M104 40 L120 26 L136 40" class="v-ink" stroke-width="5" fill="none"/>
            <path d="M111 47 L120 39 L129 47" class="v-terra" stroke-width="4.5" fill="none"/>
            <rect x="72" y="58" width="96" height="13" rx="4" class="v-field"/>
            <rect x="72" y="78" width="96" height="13" rx="4" class="v-field"/>
            <rect x="72" y="98" width="96" height="13" rx="4" class="v-field"/>
            <rect x="77" y="63" width="54" height="3" rx="1.5" class="v-type" style="--i:0"/>
            <rect x="77" y="83" width="70" height="3" rx="1.5" class="v-type" style="--i:1"/>
            <rect x="77" y="103" width="40" height="3" rx="1.5" class="v-type" style="--i:2"/>
            <rect x="72" y="119" width="96" height="16" rx="5" class="v-btn"/>
            <g class="v-pop" style="--i:4"><circle cx="180" cy="22" r="15" class="v-ok"/><path d="M173 22.5 l5 5 l9 -10" class="v-tick"/></g>',
        'estate' => '
            <path d="M30 140 H210" class="v-ground"/>
            <g class="v-rise" style="--i:0"><rect x="66" y="52" width="62" height="88" rx="4" class="v-bld"/>
                <rect x="76" y="64" width="12" height="12" rx="2" class="v-win"/><rect x="106" y="64" width="12" height="12" rx="2" class="v-win"/>
                <rect x="76" y="86" width="12" height="12" rx="2" class="v-win"/><rect x="106" y="86" width="12" height="12" rx="2" class="v-win"/>
                <rect x="89" y="114" width="16" height="26" rx="2" class="v-door"/></g>
            <g class="v-rise" style="--i:1"><rect x="134" y="82" width="44" height="58" rx="4" class="v-bld2"/>
                <rect x="143" y="93" width="10" height="10" rx="2" class="v-win"/><rect x="159" y="93" width="10" height="10" rx="2" class="v-win"/>
                <rect x="143" y="112" width="10" height="10" rx="2" class="v-win"/><rect x="159" y="112" width="10" height="10" rx="2" class="v-win"/></g>
            <g class="v-drop" style="--i:3"><path d="M97 12 c-9 0 -15 7 -15 15 c0 11 15 21 15 21 s15 -10 15 -21 c0 -8 -6 -15 -15 -15z" class="v-pin"/><circle cx="97" cy="27" r="5" class="v-pin-dot"/></g>',
        'units' => (function () {
            $out = '';
            $i = 0;
            foreach ([16, 76] as $y) {
                foreach ([38, 98, 158] as $x) {
                    $out .= '<g class="v-pop" style="--i:' . $i++ . '"><rect x="' . $x . '" y="' . $y . '" width="46" height="50" rx="8" class="v-tile"/>'
                        . '<path d="M' . ($x + 10) . ' ' . ($y + 22) . ' l13 -11 l13 11" class="v-roof"/>'
                        . '<rect x="' . ($x + 17) . '" y="' . ($y + 27) . '" width="12" height="15" rx="2" class="v-door"/></g>';
                }
            }
            return $out . '<g class="v-pop" style="--i:6"><rect x="89" y="142" width="62" height="16" rx="8" class="v-chip"/><text x="120" y="153.5" class="v-chip-t">6 units</text></g>';
        })(),
        'tenant' => '
            <g class="v-slide" style="--i:0"><rect x="40" y="30" width="160" height="100" rx="14" class="v-card"/>
                <circle cx="78" cy="68" r="20" class="v-avatar"/><circle cx="78" cy="62" r="7" class="v-face"/><path d="M66 81 a12 10 0 0 1 24 0" class="v-face"/>
                <rect x="110" y="54" width="70" height="8" rx="4" class="v-line-d"/><rect x="110" y="70" width="50" height="6" rx="3" class="v-line"/>
                <rect x="58" y="104" width="10" height="14" rx="2.5" class="v-phone"/><rect x="76" y="108" width="84" height="6" rx="3" class="v-type" style="--i:2"/></g>
            <g class="v-pop" style="--i:4"><circle cx="196" cy="34" r="15" class="v-plus"/><path d="M196 27 v14 M189 34 h14" class="v-tick"/></g>',
        'lease' => '
            <rect x="62" y="12" width="116" height="136" rx="10" class="v-card"/>
            <rect x="78" y="30" width="60" height="7" rx="3.5" class="v-line-d"/>
            <rect x="78" y="46" width="84" height="5" rx="2.5" class="v-line"/><rect x="78" y="58" width="78" height="5" rx="2.5" class="v-line"/>
            <rect x="78" y="70" width="84" height="5" rx="2.5" class="v-line"/><rect x="78" y="82" width="52" height="5" rx="2.5" class="v-line"/>
            <path d="M80 122 H162" class="v-sigline"/>
            <path d="M84 116 c6 -14 10 -14 10 -2 c0 8 6 -12 12 -8 c4 3 -2 10 4 8 c6 -2 10 -10 14 -6 c3 3 6 2 12 -2" class="v-sign"/>
            <g class="v-pop" style="--i:5"><rect x="140" y="128" width="72" height="22" rx="11" class="v-ok"/><text x="176" y="143" class="v-ok-t">Occupied</text></g>',
        'invoices' => '
            <g class="v-fan" style="--i:2;--r:9deg;--x:34px"><rect x="74" y="20" width="96" height="120" rx="10" class="v-card v-back"/></g>
            <g class="v-fan" style="--i:1;--r:4deg;--x:16px"><rect x="74" y="20" width="96" height="120" rx="10" class="v-card v-back"/></g>
            <g><rect x="74" y="20" width="96" height="120" rx="10" class="v-card"/>
                <text x="88" y="44" class="v-inv">INV-00001</text>
                <rect x="88" y="56" width="66" height="5" rx="2.5" class="v-line"/><rect x="88" y="68" width="50" height="5" rx="2.5" class="v-line"/>
                <path d="M88 96 H156" class="v-sigline"/>
                <text x="156" y="118" class="v-amt">UGX 450,000</text></g>
            <g class="v-spin-wrap"><circle cx="58" cy="118" r="17" class="v-plus"/><path class="v-spin" d="M50 113 a9 9 0 0 1 16 2 m0 -6 v6 h-6 M66 123 a9 9 0 0 1 -16 -2 m0 6 v-6 h6"/></g>',
        'tenant-pay' => '
            <rect x="48" y="10" width="76" height="140" rx="14" class="v-phone-body"/>
            <rect x="55" y="22" width="62" height="114" rx="6" class="v-screen"/>
            <text x="86" y="48" class="v-scr-s">Pay rent</text>
            <text x="86" y="62" class="v-scr-s">UGX</text><text x="86" y="76" class="v-scr-b">450,000</text>
            <rect x="64" y="86" width="44" height="6" rx="3" class="v-bar"/>
            <rect x="64" y="86" width="44" height="6" rx="3" class="v-bar-fill"/>
            <g class="v-pop" style="--i:3"><circle cx="86" cy="112" r="12" class="v-ok"/><path d="M80.5 112.5 l4 4 l7 -8" class="v-tick"/></g>
            <g class="v-slide-r" style="--i:5"><rect x="136" y="44" width="72" height="84" rx="8" class="v-card"/>
                <text x="172" y="64" class="v-rcpt">Receipt</text>
                <rect x="148" y="74" width="48" height="5" rx="2.5" class="v-line"/><rect x="148" y="86" width="36" height="5" rx="2.5" class="v-line"/>
                <rect x="148" y="104" width="48" height="12" rx="6" class="v-paid"/><text x="172" y="113" class="v-paid-t">PAID</text></g>',
    ];

    return '<svg class="tl-visual" viewBox="0 0 240 160" role="img" aria-hidden="true">' . ($svg[$key] ?? '') . '</svg>';
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Getting Started With Primora — Step-by-Step Videos</title>
    <meta name="description" content="See how a landlord goes from sign-up to the first rent payment in Primora: add an estate, units, a tenant and a lease, then let invoices and mobile money do the rest. Short videos for each step.">
    <meta name="theme-color" content="#1c2230">
<?php if (!empty($config['staging'])): ?>
    <meta name="robots" content="noindex, nofollow">
<?php endif; ?>
    <link rel="canonical" href="<?= e(rtrim($config['site_url'], '/')) ?>/guides.php">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="Primora">
    <meta property="og:title" content="From Sign-Up to First Rent Payment — Primora">
    <meta property="og:description" content="Seven short steps, each with a video, on the web and in the app.">
    <meta property="og:url" content="<?= e(rtrim($config['site_url'], '/')) ?>/guides.php">
    <link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
    <link rel="preload" href="assets/fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&display=swap">
    <link rel="stylesheet" href="assets/css/style.css?v=9">
    <link rel="stylesheet" href="assets/css/guides.css?v=1">
    <script>document.documentElement.classList.add('js');</script>
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<?php if (!empty($config['staging'])): ?>
<div style="background:#c1704a; color:#fff; text-align:center; font-size:13px; padding:6px 16px;">Staging site: plans and sign-in links point to the staging app.</div>
<?php endif; ?>

<header class="site-header is-plain">
    <div class="container nav">
        <a href="./" class="brand" aria-label="Primora home">
            <?= logoMark() ?>
            <span class="brand-text">
                <span class="brand-name">Primora</span>
                <span class="brand-tag">PROPTECH</span>
            </span>
        </a>
        <div class="g-nav">
            <a class="legal-back" href="./">Home</a>
            <a class="btn btn-primary btn-sm" href="<?= e($signup) ?>">Start free trial</a>
        </div>
    </div>
</header>

<main id="main">

<section class="g-hero">
    <div class="container">
        <span class="eyebrow">Step-by-step guides</span>
        <h1>From Sign-Up to <em>First Rent Payment</em></h1>
        <p class="g-lead">Seven steps take you from a new account to rent arriving by mobile money. Each one has a short video, on a computer and on the Primora app.</p>
        <ol class="g-jump" aria-label="Steps">
            <?php foreach ($steps as $i => [$key, $iconName, $title]): ?>
            <li><a href="#<?= e($key) ?>"><span><?= $i + 1 ?></span><?= e($title) ?></a></li>
            <?php endforeach; ?>
        </ol>
    </div>
</section>

<section class="g-timeline-wrap" aria-label="Getting started timeline">
    <div class="container">
        <div class="tl-wrap">
        <span class="tl-rail" aria-hidden="true"><span class="tl-rail-fill"></span></span>
        <ol class="timeline">
            <?php foreach ($steps as $i => [$key, $iconName, $title, $text, $points]): ?>
            <li class="tl-step" id="<?= e($key) ?>">
                <div class="tl-node" aria-hidden="true"><?= icon($iconName) ?></div>
                <article class="tl-card">
                    <div class="tl-body">
                        <span class="tl-num">Step <?= $i + 1 ?> of <?= count($steps) ?></span>
                        <h2><?= e($title) ?></h2>
                        <p><?= e($text) ?></p>
                        <ul class="tl-points">
                            <?php foreach ($points as $point): ?>
                            <li><?= icon('check') ?><?= e($point) ?></li>
                            <?php endforeach; ?>
                        </ul>
                        <?= video_buttons($videos, $key, $title) ?>
                        <button class="tl-copy" type="button" data-anchor="<?= e($key) ?>"><?= icon('link') ?><span>Copy link to this step</span></button>
                    </div>
                    <div class="tl-art"><?= step_visual($key) ?></div>
                </article>
            </li>
            <?php endforeach; ?>
            <li class="tl-step tl-end">
                <div class="tl-node" aria-hidden="true"><?= icon('check') ?></div>
                <p class="tl-done"><strong>You’re up and running.</strong> From here, Primora raises invoices, sends reminders and matches payments every day.</p>
            </li>
        </ol>
        </div>
    </div>
</section>

<section class="g-more" aria-labelledby="more-title">
    <div class="container">
        <div class="section-head">
            <span class="eyebrow">More guides</span>
            <h2 class="section-title" id="more-title">Everyday Tasks, <em>Shown Step by Step</em></h2>
        </div>
        <div class="g-more-grid">
            <?php foreach ($more as [$key, $iconName, $title, $text]): ?>
            <article class="g-tile" id="<?= e($key) ?>">
                <span class="g-tile-icon"><?= icon($iconName) ?></span>
                <h3><?= e($title) ?></h3>
                <p><?= e($text) ?></p>
                <?= video_buttons($videos, $key, $title) ?>
            </article>
            <?php endforeach; ?>
        </div>
    </div>
</section>

<section class="g-cta">
    <div class="container">
        <div class="cta-box">
            <div>
                <h2>Ready to Try It <em>Yourself?</em></h2>
                <p>Start a free trial and follow along with the videos. No card required.</p>
            </div>
            <div class="cta-actions">
                <a class="btn btn-primary" href="<?= e($signup) ?>">Start your free trial <?= icon('arrow') ?></a>
                <a class="btn btn-outline-light" href="./#contact">Talk to us</a>
            </div>
        </div>
    </div>
</section>

</main>

<dialog class="vid-modal" id="vid-modal" aria-labelledby="vid-modal-title">
    <div class="vid-modal-head">
        <h2 id="vid-modal-title">Video</h2>
        <a class="vid-modal-open" id="vid-modal-open" href="#" target="_blank" rel="noopener"><?= icon('external') ?><span>Open in new tab</span></a>
        <button class="vid-modal-close" type="button" aria-label="Close video"><?= icon('close') ?></button>
    </div>
    <div class="vid-frame"><iframe id="vid-modal-frame" title="How-to video" allow="autoplay; fullscreen; encrypted-media"></iframe></div>
</dialog>

<footer class="site-footer" style="padding:28px 0;">
    <div class="container">
        <div class="footer-bottom" style="margin-top:0; padding-top:0; border-top:0;">
            <span>© <?= $year ?> Primora. All rights reserved. · <a href="./">Home</a> · <a href="terms.php">Terms</a> · <a href="privacy.php">Privacy</a> · <a href="<?= e($login) ?>">Sign in</a></span>
            <span>Made in Uganda</span>
        </div>
    </div>
</footer>

<script src="assets/js/guides.js?v=1" defer></script>
</body>
</html>
