<?php
/*
|--------------------------------------------------------------------------
| Primora website settings
|--------------------------------------------------------------------------
| Everything you are likely to change lives in this one file.
| Edit it before uploading to Namecheap.
*/

$config = [

    // Where the Primora app itself lives. "Sign in" and "Start free trial"
    // buttons point here (…/login and …/signup).
    // Local preview uses the dev server; change to your live app URL, e.g.
    // 'https://app.yourdomain.com'
    'app_url' => 'https://app.primoraproptech.com',

    // Public address of this website (used for SEO/social link previews).
    'site_url' => 'https://www.primoraproptech.com',

    // Contact details shown on the page. Leave a value empty ('') to hide it.
    'contact_email' => 'info@primoraproptech.com',
    'contact_phone' => '+256 757 389014',
    'whatsapp'      => '',        // digits only, e.g. '256700000000'
    'address'       => 'NWSC Station, Fourth Street, Lugogo, Kololo IV, Kampala Central Division, Kampala, Uganda',

    // Used on the Terms of Service and Privacy Policy pages (terms.php, privacy.php).
    'company_name'  => 'Primora Proptech Limited',
    'support_email' => 'support@primoraproptech.com',
    'support_phone' => '+256 757 389014',

    // Rent by USSD: tenants dial this on any phone (Yo! Custom USSD, live since Nov 2026).
    'ussd_code' => '*217*617#',

    // Android app download. The APK files live in downloads/ (git-ignored; see README.md).
    // The live site offers 'android_apk', the staging copy 'android_apk_staging'.
    'android_apk'         => 'downloads/primora.apk',
    'android_apk_staging' => 'downloads/primora-staging.apk',
    'android_version'     => '1.0.0',

    // How-to videos shown on guides.php (the step-by-step page).
    // Paste each video's share link: Google Drive ("Share" → "Anyone with the link"
    // → "Copy link") or YouTube. 'computer' is the website version, 'phone' the app
    // version. Leave a link empty ('') and its button is hidden.
    'videos' => [
        // The onboarding timeline, in order
        'signup'         => [
            'computer' => 'https://drive.google.com/file/d/1fl3_lrONiDmLlb2DVjuAlMGRu21Zoo9r/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1Pgj9rFtNVnGZ-x-6piNUbjY9xx1RoTQF/view?usp=drive_link'
            ],  // 1. Landlord signs up
        'estate'         => [
            'computer' => 'https://drive.google.com/file/d/1wxDPizHXoDs4u6LuglMEeBcu0GthCQrV/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1RS_VG26x8BIOvydv2USZcBqsDItDfrYa/view?usp=drive_link'
            ],  // 2. Add an estate
        'units'          => [
            'computer' => 'https://drive.google.com/file/d/1o9fTwUC8Rg2hmioUuRz04BJDDuOSNsHg/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1T-rt7TfD1mHsqOHyAW-tqWvE1ontoLAm/view?usp=drive_link'
            ],  // 3. Add units
        'tenant'         => [
            'computer' => 'https://drive.google.com/file/d/1y2tWlsYePBxCjMYnoOLJIUrCaxHJ21DH/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1hYSBXmRhcMIxxCOidC53rXHrzqYBZiPf/view?usp=drive_link'
            ],  // 4. Add a tenant
        'lease'          => [
            'computer' => 'https://drive.google.com/file/d/18O3Vdcnhf8ihiidbGugZt0LREUgDjV-9/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/15Wys0TNzXhQ7PHMq7QJfdNuQy7HIoDWx/view?usp=drive_link'
            ],  // 5. Start a lease
        'invoices'       => [
            'computer' => 'https://drive.google.com/file/d/1I8fntb2Wih82j094yF2qb5kOA2WAxIN_/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1JlK4M9UUh8HnL7vI_wDT5cJh26O12JOk/view?usp=drive_link'
            ],  // 6. How invoices are raised
        'tenant-pay'     => [
            'computer' => 'https://drive.google.com/file/d/1EmpRoomh-JxkIhOV6dJclxSZKmw9mkxH/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/12-7IiNzs76iPbJZJsjteh6HeiOughKXC/view?usp=drive_link'
            ],  // 7. Tenant pays by mobile money
        // More guides (below the timeline)
        'subscription'   => [
            'computer' => 'https://drive.google.com/file/d/1EtNYYSk9khJFeyrtMBKGSTajXX-fG3cD/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1W6KvBlLgYe9X1A2SvkWH7MeXWTPBg0-Y/view?usp=drive_link'
            ],  // Pay for your Primora plan
        'cash'           => [
            'computer' => 'https://drive.google.com/file/d/1blSX-fwr9tJenGeIppVglJndg82_K_Fm/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1sB7kaZt2EgpQlr5AwZnOb5w-kNJ1ANWp/view?usp=drive_link'
            ],  // Record a cash payment
        'tenant-signin'  => [
            'computer' => 'https://drive.google.com/file/d/1Halp9WB-Ov4en5GGZcwzrVz_QKcNF40Q/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1bakbU9KXfAuozZiTwlqU_4bva360ZHc7/view?usp=drive_link'
            ],  // Tenant signs in with an SMS code
        'tenant-bills'   => [
            'computer' => 'https://drive.google.com/file/d/1iRQrcSvCXwgeA-4CX37lI6m5Unpz-6DS/view?usp=drive_link',
            'phone' => 'https://drive.google.com/file/d/13_kTyNPAXJlRTjoPWNHgn5N4ZwVtjUi1/view?usp=drive_link'
            ],  // Tenant views their bills
        'issue'          => [
            'computer' => 'https://drive.google.com/file/d/1gVRnio9sd9aA8FuqIKDZPBNkAdLrD0f2/view?usp=drive_link', 
            'phone' => 'https://drive.google.com/file/d/1tRFlcxsF0Dqn-wfZVJlUN978K-Ya3ZRj/view?usp=drive_link'
            ],  // Tenant reports an issue, landlord replies
    ],

    // Contact form delivery.
    // mail_to:   inbox that receives enquiries from the contact form.
    // mail_from: must be an address on YOUR hosted domain (e.g. no-reply@yourdomain.com),
    //            otherwise Namecheap's mail server may reject or spam-folder it.
    'mail_to'   => 'info@primoraproptech.com',
    'mail_from' => 'no-reply@primoraproptech.com',

    // Live pricing: the site reads the plans marked "Show on website" in the
    // staff portal from the app's API. The key is a secret, so it is NOT set
    // here: put it in config.local.php (see config.local.example.php).
    'plans_api' => [
        'url' => 'https://app.primoraproptech.com/api/website/plans',
        'key' => '',
        'cache_minutes' => 15,
    ],

    // Fallback pricing, used only if the app can't be reached and nothing is
    // cached yet. Each tier: [min units, max units (null = no limit), monthly, quarterly, annual]
    'currency' => 'UGX',
    'tiers' => [
        [1,  6,    15000, 45000,  180000],
        [7,  12,   20000, 60000,  240000],
        [13, 20,   25000, 75000,  300000],
        [21, 30,   30000, 90000,  360000],
        [31, 40,   35000, 105000, 420000],
        [41, 50,   40000, 120000, 480000],
        [51, null, 50000, 150000, 600000],
    ],
];

// Machine/server-specific settings and secrets (not in git, not web-readable).
if (is_file(__DIR__.'/config.local.php')) {
    $config = array_replace_recursive($config, require __DIR__.'/config.local.php');
}

return $config;
