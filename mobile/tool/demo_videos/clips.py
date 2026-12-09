"""
The Primora how-to clips (mobile). Each clip is one function; run them in order
the first time, since later clips use the demo landlord the first one creates.

  python mobile/tool/demo_videos/clips.py              # all clips
  python mobile/tool/demo_videos/clips.py estate units # some clips
  python mobile/tool/demo_videos/clips.py --cleanup    # delete the demo landlord

Needs: the emulator running, the local server on :8000 started with
MAIL_MAILER=log, and the debug app installed (see README.md).
"""

import subprocess
import sys
from pathlib import Path

import demo
from demo import Clip, Web, tap, fill, find, wait, wait_for, scroll_to, hide_keyboard, type_text, launch_app, app_tap

ROOT = Path(__file__).resolve().parents[3]  # the Laravel app
PHP = r'C:\dev-tools\php8.4.25\php.exe'
SITE = 'http://app.primoraproptech.com'  # mapped to the local server inside the emulator's Chrome

# The demo landlord (fictional).
COMPANY = 'Acacia Homes Ltd'
NAME = 'Sarah Nakato'
EMAIL = 'sarah.nakato@example.com'
PHONE = '772 555 014'
PASSWORD = 'Acacia-Homes-2026'

ESTATE = 'Acacia Court'
DISTRICT = 'Wakiso'
ADDRESS = 'Plot 12, Kira Road'
UNITS = [('A1', '2 bedrooms, self-contained'), ('A2', '1 bedroom')]

TENANT = dict(name='John Mukasa', phone='0701 555 032', email='john.mukasa@example.com', id_number='CM90012345ABCD',
              kin='Grace Mukasa', kin_phone='0772 555 078')
RENT, DEPOSIT = '850000', '850000'


def artisan_php(code: str, app_url: str | None = None) -> str:
    """Runs PHP in the Laravel app (tinker), e.g. to read or tidy demo data."""
    env = dict(**__import__('os').environ)
    if app_url:
        env['APP_URL'] = app_url
    r = subprocess.run([PHP, 'artisan', 'tinker', '--execute', code], cwd=ROOT, capture_output=True, text=True, env=env)
    if r.returncode or 'Exception' in r.stdout or 'Error' in r.stdout:
        raise RuntimeError(r.stderr or r.stdout)
    return r.stdout.strip()


def cleanup():
    """Deletes the demo landlord and every row tagged with it (local database only)."""
    print(artisan_php(f'''
        $l = DB::table("landlords")->where("contact_email", "{EMAIL}")->first();
        if (!$l) {{ echo "no demo landlord"; return; }}
        $users = DB::table("users")->where("landlord_id", $l->id)->pluck("id");
        $tables = collect(DB::select("SELECT TABLE_NAME AS t FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND COLUMN_NAME = 'landlord_id'"))->pluck("t");
        DB::statement("SET FOREIGN_KEY_CHECKS=0");
        try {{
            DB::table("personal_access_tokens")->where("tokenable_type", "App\\\\Models\\\\User")->whereIn("tokenable_id", $users)->delete();
            foreach ($tables as $t) {{ DB::table($t)->where("landlord_id", $l->id)->delete(); }}
            DB::table("landlords")->where("id", $l->id)->delete();
        }} finally {{
            DB::statement("SET FOREIGN_KEY_CHECKS=1");
        }}
        echo "deleted demo landlord ".$l->id." from ".$tables->count()." tables";
    '''))


# --- 1. Sign up ------------------------------------------------------------------------------

def signup():
    cleanup()  # start from no demo landlord (the email must be new)
    demo.shell('pm clear com.android.chrome')
    demo.open_in_chrome(f'{SITE}/signup')
    wait(6)
    if demo.exists('No thanks'):  # Chrome's first-run question
        tap('No thanks', pause=1.5)
    demo.prepare_device()
    demo.shell('pm clear ' + demo.APP)  # the app starts signed out
    web = Web('/signup')
    web.wait_for('input[name=company_name]')
    wait(1)

    with Clip('01-sign-up', 'Sign up for an account') as c:
        c.say('Open app.primoraproptech.com/signup on your phone',
              'To create your Primora account, open app dot primora proptech dot com, slash sign up, in the browser on your phone.')
        wait(2.5)
        c.say('Step 1: enter your company or landlord name', 'Step one. Enter your company name, or your own name if you are an individual landlord. Then tap Continue.')
        web.fill('input[name=company_name]', COMPANY)
        web.tap('text=Continue', pause=1.2)

        c.say('Step 2: your name, email and phone number', 'Step two. Enter your name, your email address and your phone number. You will use the email to sign in.')
        web.fill('input[name=name]', NAME)
        web.fill('input[name=email]', EMAIL)
        web.fill('input[placeholder="772 123456"]', PHONE)
        c.say('Tap Continue')
        web.tap('text=Continue', pause=1.2)

        c.say('Step 3: choose a password', 'Step three. Choose a password, and type it again to confirm it.')
        web.fill('input[name=password]', PASSWORD)
        web.fill('input[name=password_confirmation]', PASSWORD)
        c.say('Agree to the Terms of Service and Privacy Policy', 'Tick the box to agree to the Terms of Service and the Privacy Policy.')
        web.tap('input[name=terms]', pause=1.0)
        c.say('Tap Create account')
        web.tap('text=Create account', pause=1.0)

        for _ in range(40):  # the "verify your email" page
            if 'verify' in web.url():
                break
            wait(0.5)
        wait(1)
        c.say('We email you a link to confirm your address', 'Your account is created. We send you an email with a link to confirm your address.')
        wait(3)

        # "Opening the email": the real verification link, signed for the address Chrome uses.
        link = artisan_php(f'''
            $u = App\\Models\\User::where("email", "{EMAIL}")->firstOrFail();
            echo Illuminate\\Support\\Facades\\URL::temporarySignedRoute("verification.verify", now()->addHour(), ["id" => $u->id, "hash" => sha1($u->email)]);
        ''', app_url=SITE).splitlines()[-1]
        c.say('Open the email and tap the link: your email is confirmed', 'Open that email and tap the link. Your email address is now confirmed.')
        web.js(f'location.href = {__import__("json").dumps(link)}')
        for _ in range(40):  # wait for the confirmed page (the dashboard) to load
            wait(0.5)
            try:
                if '/email/verify' not in web.url() and web.js('document.readyState') == 'complete':
                    break
            except Exception:
                pass
        wait(2.5)

        c.say('Now open the Primora app and sign in', 'Now open the Primora app, and sign in with your email and password.')
        launch_app()
        wait_for('Landlord sign in', timeout=40)
        wait(1)
        fill('Email', EMAIL)
        fill('Password', PASSWORD)
        hide_keyboard()
        c.say('Tap Sign in')
        tap('Sign in', pause=1.0)
        wait_for(lambda n: 'Occupancy' in n.label, timeout=60)
        c.say("You're in: your dashboard is ready", 'You are in. Your dashboard is ready, and you can start adding your properties.')
        wait(4)


# --- The app clips start signed in, on the dashboard. -------------------------------------------

def open_app_home():
    demo.shell('am force-stop com.android.chrome')  # frees the emulator's memory for the app
    demo.prepare_device()
    launch_app()
    wait_for(lambda n: 'Occupancy' in n.label, timeout=150)
    wait(2)


def go_to_properties():
    tap('More', contains=True, pause=1.2)
    app_tap('Properties & units', pause=1.5)


def estate():
    open_app_home()
    with Clip('02-add-an-estate', 'Add an estate') as c:
        c.say('Tap More, then Properties & units', 'To add an estate, tap More, then Properties and units.')
        go_to_properties()
        c.say('Tap the + button to add an estate', 'Tap the plus button.')
        demo.tap_fab()
        wait_for(lambda n: 'Name' in n.label and n.cls.endswith('EditText'))
        c.say('Give the estate a name', 'Give the estate a name, for example Acacia Court.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and 'Name' in n.label, ESTATE)
        c.say('Choose its district', 'Start typing the district, then pick it from the list.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and 'District' in n.label, DISTRICT[:4])
        tap(DISTRICT, pause=1.0)
        c.say('Add the address (optional)', 'You can also add the address. This is optional.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and 'Address' in n.label, ADDRESS)
        hide_keyboard()
        c.say('Tap Add property')
        demo.app_tap(lambda n: n.label == 'Add property' and not n.cls.endswith('EditText'), pause=1.0)
        wait_for(lambda n: ESTATE in n.label and not n.cls.endswith('EditText'))
        c.say(f'{ESTATE} is added. Next, add its units', f'{ESTATE} is added to your properties. Next, add its units.')
        wait(3)


def units():
    open_app_home()
    with Clip('03-add-units', 'Add units to an estate') as c:
        c.say('Open More, then Properties & units', 'To add units, tap More, then Properties and units.')
        go_to_properties()
        c.say(f'Tap the estate, {ESTATE}', f'Open the estate, {ESTATE}.')
        app_tap(ESTATE, contains=True, pause=2.0)
        for i, (unit, description) in enumerate(UNITS):
            c.say('Tap Add unit', 'Tap Add unit.') if i == 0 else c.say('Add the next unit the same way', 'Add the next unit the same way.')
            app_tap('Add unit', pause=1.5)
            wait_for(lambda n: n.cls.endswith('EditText') and 'Unit name' in n.label)
            if i == 0:
                c.say('Enter the unit name, e.g. A1', 'Enter the unit name or number, for example A 1.')
            demo.app_fill(lambda n: n.cls.endswith('EditText') and 'Unit name' in n.label, unit)
            if i == 0:
                c.say('A new unit is Vacant. Add a short description', 'A new unit starts as vacant. Add a short description, such as the number of bedrooms.')
            demo.app_fill(lambda n: n.cls.endswith('EditText') and 'Description' in n.label, description)
            hide_keyboard()
            if i == 0:
                c.say('Tap Add unit')
            demo.app_tap(lambda n: n.label == 'Add unit' and not n.cls.endswith('EditText'), pause=1.0)
            wait_for(lambda n: n.label.startswith(unit) and '#' in n.label)  # the unit in the estate's list, with its code
        c.say(f'Both units are listed under {ESTATE}', f'Both units are now listed under {ESTATE}, ready to be let.')
        wait(3)


def tenant():
    open_app_home()
    t = TENANT
    with Clip('04-add-a-tenant', 'Add a tenant') as c:
        c.say('Tap Tenants, then the + button', 'To add a tenant, tap Tenants, then the plus button.')
        tap('Tenants', contains=True, pause=1.5)
        demo.tap_fab()
        wait_for(lambda n: n.cls.endswith('EditText') and 'Full name' in n.label)
        c.say("Enter the tenant's name and contacts", 'Enter the full name of the tenant, their phone number and email address.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and 'Full name' in n.label, t['name'])
        demo.app_fill(lambda n: n.cls.endswith('EditText') and n.label.startswith('Phone'), t['phone'])
        demo.app_fill(lambda n: n.cls.endswith('EditText') and n.label.startswith('Email'), t['email'])
        c.say('Their ID: type and number', 'Choose the type of ID, and enter its number.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and 'ID number' in n.label, t['id_number'])
        c.say('Someone to call in an emergency', 'Add an emergency contact: their name, how they are related, and their phone number.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and n.label.startswith('Name'), t['kin'])
        demo.app_fill(lambda n: n.cls.endswith('EditText') and n.label.startswith('Phone') and n.bounds[1] > 600 and not n.text, t['kin_phone'])
        hide_keyboard()
        c.say('Tap Add tenant')
        demo.app_tap(lambda n: n.label == 'Add tenant' and not n.cls.endswith('EditText'), pause=1.0)
        wait_for(lambda n: TENANT['name'] in n.label and not n.cls.endswith('EditText'))
        c.say(f"{t['name']} is added to your tenants", f"{t['name']} is added to your tenants. Next, give them a lease.")
        wait(3)


def lease():
    open_app_home()
    with Clip('05-add-a-lease', 'Add a lease') as c:
        c.say('Tap More, then Leases', 'To start a lease, tap More, then Leases.')
        tap('More', contains=True, pause=1.2)
        app_tap('Leases', pause=1.5)
        c.say('Tap the + button to start a lease', 'Tap the plus button.')
        demo.tap_fab()
        c.say('Choose the tenant', 'Choose the tenant.')
        app_tap(lambda n: n.label.startswith('Tenant') and 'Choose' in n.label, pause=1.5)
        tap(TENANT['name'], contains=True, pause=1.2)
        c.say('Choose a vacant unit', 'Then choose one of your vacant units.')
        app_tap(lambda n: n.label.startswith('Unit') and 'Choose' in n.label, pause=1.5)
        tap(f'{UNITS[0][0]}', contains=True, pause=1.2)
        c.say('Enter the rent and how often it is paid', 'Enter the rent, and how often it is paid. Monthly is the default.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and 'Rent' in n.label, RENT)
        c.say('The security deposit, and how many months are paid upfront', 'Add the security deposit, and how many months the tenant pays upfront.')
        demo.app_fill(lambda n: n.cls.endswith('EditText') and 'Deposit' in n.label, DEPOSIT)
        hide_keyboard()
        c.say('Check the start date. Primora shows the first invoices', 'Check the start date. Primora shows you the first invoices it will raise.')
        wait(3)
        c.say('Tap Start lease')
        demo.app_tap(lambda n: n.label == 'Start lease' and not n.cls.endswith('EditText'), pause=3)
        c.say('The lease is active and its first invoices are raised', 'The lease is now active, and its first invoices are raised for the tenant.')
        wait(3.5)


# --- Helpers for switching who is signed in (done off camera) ---------------------------------

def is_edit(n):
    return n.cls.endswith('EditText')


def landlord_home_visible(n):
    return 'Occupancy' in n.label


def tenant_home_visible(n):
    return 'Bills' in n.label and 'Tab' in n.label


def sign_out():
    """Signs whoever is in the app out, ending on the sign-in screen."""
    launch_app()
    wait_for(lambda n: landlord_home_visible(n) or tenant_home_visible(n) or n.label == 'Landlord sign in', timeout=60)
    if demo.exists('Landlord sign in'):
        return
    if demo.exists(lambda n: tenant_home_visible(n)):
        tap('Account', contains=True, pause=1.5)
    else:
        tap('More', contains=True, pause=1.5)
    app_tap('Sign out', pause=2)
    if demo.exists('Sign out'):  # a confirmation, if there is one
        tap('Sign out', pause=2)
    wait_for('Landlord sign in', timeout=30)


def landlord_sign_in():
    wait_for('Landlord sign in', timeout=30)
    fill('Email', EMAIL)
    fill('Password', PASSWORD)
    hide_keyboard()
    tap('Sign in', pause=1.0)
    wait_for(landlord_home_visible, timeout=60)


def tenant_code() -> str:
    """
    The latest tenant sign-in code: from the fake SMS provider (fake_sms.py) when
    the server sends SMS there, else from the app's log (SMS off on this machine).
    """
    import json
    import re
    phone = '256' + TENANT['phone'].replace(' ', '')[1:]
    sms = demo.OUT / '.sms.jsonl'
    if sms.exists():
        for line in reversed(sms.read_text(encoding='utf-8').splitlines()):
            m = json.loads(line)
            if phone in str(m.get('to')) and (code := re.search(r'(\d{6})', m.get('message') or '')):
                return code.group(1)
    log = (ROOT / 'storage' / 'logs' / 'laravel.log').read_text(encoding='utf-8', errors='replace')[-200000:]
    codes = re.findall(rf'sign-in code for {phone}: (\d{{6}})', log)
    if not codes:
        raise LookupError('No tenant sign-in code found')
    return codes[-1]


def tenant_sign_in(c: Clip | None = None):
    say = c.say if c else (lambda *a: None)
    wait_for("I'm a tenant", contains=True, timeout=30)
    say("Tenants tap I'm a tenant", "Tenants sign in with their phone number. Tap, I am a tenant.")
    tap("I'm a tenant", contains=True, pause=1.5)
    say('Enter the phone number on your tenancy', 'Enter the phone number your landlord has for you, then tap Send code.')
    demo.app_fill(lambda n: is_edit(n) and 'Phone number' in n.label, TENANT['phone'])
    hide_keyboard()
    demo.app_tap('Send code', pause=1.0)
    wait_for('Enter your code', timeout=30)
    say('We text you a 6-digit code: enter it', 'We send you a six digit code by SMS. No password is needed. Enter the code.')
    wait(1)
    box = find(lambda n: is_edit(n))
    if not box.focused:  # tapping a box that already has the cursor pops up "Paste"
        tap(xy=box.center, pause=0.8)
    demo.type_text(tenant_code())
    wait(2)  # the app signs in by itself once all six digits are in (no Back to hide the keyboard: it would close the app)
    if demo.exists(lambda n: n.label == 'Sign in' and not is_edit(n)):
        demo.app_tap(lambda n: n.label == 'Sign in' and not is_edit(n), pause=1.0)
    wait_for(tenant_home_visible, timeout=150)


def demo_lease_php(code: str) -> str:
    """Runs PHP with $lease = the demo tenant's lease, inside the demo landlord."""
    return artisan_php(f'''
        $l = App\\Models\\Landlord::where("contact_email", "{EMAIL}")->firstOrFail();
        echo App\\Services\\CurrentLandlord::runAs($l->id, function () {{
            $lease = App\\Models\\Lease::whereHas("tenant", fn ($q) => $q->where("name", "{TENANT['name']}"))->latest("id")->firstOrFail();
            {code}
        }});
    ''')


# --- 6. Paying for the subscription --------------------------------------------------------------

def subscription():
    open_app_home()
    with Clip('06-pay-for-your-plan', 'Pay for your Primora plan') as c:
        c.say('Tap More, then Plan', 'To pay for your Primora plan, tap More, then Plan.')
        tap('More', contains=True, pause=1.2)
        app_tap(lambda n: n.label.startswith('Plan'), pause=2)
        c.say('Your trial and units are shown at the top', 'At the top you can see your free trial, and how many units you have.')
        wait(1)
        c.say('Choose how often to pay', 'Choose how often you want to pay: monthly, quarterly or annually.')
        tap('Quarterly', pause=1.2)
        tap('Monthly', pause=1.0)
        c.say('Choose your plan', 'Choose the plan that suits you.')
        app_tap(lambda n: n.label.startswith('Basic'), pause=1.2)
        c.say('Check the mobile money number', 'Check the MTN or Airtel number to pay from, then tap Pay.')
        demo.app_tap(lambda n: n.label.startswith('Pay UGX'), pause=1.0)
        c.say('Approve the prompt on your phone with your PIN', 'A payment prompt goes to that phone. Approve it with your mobile money PIN.')
        wait_for('Payment received', timeout=60)
        c.say('Payment received: your plan is paid', 'Payment received. Your plan is now paid, and the date it runs to is shown.')
        wait(1.5)
        tap('Done', pause=2)


# --- 7. How invoices are raised -----------------------------------------------------------------

def invoices():
    open_app_home()
    with Clip('07-how-invoices-are-raised', 'How invoices are raised') as c:
        c.say('Tap Invoices', 'Let us see how invoices are raised. Tap Invoices.')
        tap('Invoices', contains=True, pause=2)
        c.say('Starting a lease raised its first invoices', 'When you started the lease, Primora raised its first invoices: the rent, and the security deposit.')
        wait(1)
        c.say('Open an invoice to see its details', 'Open an invoice to see its details and any payments.')
        app_tap(lambda n: 'rent' in n.label and TENANT['name'] in n.label, pause=2.5)
        wait(2)
        demo.shell('input keyevent KEYCODE_BACK')
        wait(1.5)
        c.say('After that, rent is invoiced on each due date', 'After that, you do nothing. Primora raises the next rent invoice automatically, on each due date.')
        demo_lease_php('$i = app(App\\Services\\InvoicingService::class)->createRecurringInvoice($lease); return $i->number;')
        demo.shell('input swipe 540 700 540 1500 400')  # pull to refresh
        wait(2.5)
        c.say("Here is the next month's rent, raised for you", "Here is the next month's rent, raised for you, and the tenant is notified.")
        wait(1)
        c.say('For other bills, tap + to raise one', 'For other bills, like water or a service charge, tap the plus button.')
        demo.tap_fab()
        c.say('Choose the tenant and lease', 'Choose the tenant and lease.')
        app_tap(lambda n: n.label.startswith('Tenant and lease'), pause=1.5)
        tap(TENANT['name'], contains=True, pause=1.2)
        c.say('Choose the type, then a title and amount', 'Choose the type of bill, then give it a title and an amount.')
        demo.choose(lambda n: n.label.startswith('Type'), 'Utility (water, power, service charge…)')
        demo.app_fill(lambda n: is_edit(n) and n.label.startswith('Title'), 'Water bill, December')
        demo.app_fill(lambda n: is_edit(n) and n.label.startswith('Amount'), '45000')
        hide_keyboard()
        c.say('Tap Raise invoice', 'Check the dates, then tap Raise invoice.')
        demo.app_tap(lambda n: n.label == 'Raise invoice' and not is_edit(n), pause=1.0)
        wait_for(lambda n: 'Water bill' in n.label and not is_edit(n), timeout=40)
        c.say('The bill is added to the tenant\'s invoices', 'The water bill is added to the tenant\'s invoices.')
        wait(1)


# --- 8. Recording a cash payment -----------------------------------------------------------------

def cash_payment():
    open_app_home()
    with Clip('08-record-a-cash-payment', 'Record a cash payment') as c:
        c.say('On the dashboard, tap Record payment', 'When a tenant pays you in cash, tap Record payment on the dashboard.')
        app_tap(lambda n: n.label == 'Record payment' and not is_edit(n), pause=2)
        c.say('Choose who paid', 'Choose who paid.')
        app_tap(lambda n: n.label.startswith('Tenant'), pause=1.5)
        tap(TENANT['name'], contains=True, pause=1.5)
        c.say('Enter the amount received', 'Enter the amount you received.')
        demo.app_fill(lambda n: is_edit(n) and 'Amount' in n.label, RENT)
        hide_keyboard()
        c.say('How they paid: Cash', 'Under How they paid, Cash is already chosen. Check the date.')
        wait(1)
        c.say('It pays their oldest unpaid invoices first', 'Primora uses it to pay their oldest unpaid invoices first. Anything extra is kept as credit.')
        wait(1)
        c.say('Tap Record payment', 'Tap Record payment.')
        demo.app_tap(lambda n: n.label == 'Record payment' and not is_edit(n), pause=1.0)
        wait_for(lambda n: 'Payment recorded' in n.label, timeout=40)
        c.say('Recorded: what the tenant owes goes down', 'The payment is recorded, and what the tenant owes goes down.')
        wait(1)
        c.say('Open it under Payments', 'To see it, tap Payments, then open the payment.')
        tap('Payments', contains=True, pause=2)
        app_tap(lambda n: TENANT['name'] in n.label and not is_edit(n), pause=2.5)
        c.say('See what it paid, and share the receipt', 'You can see which invoices it paid, and download or share the receipt.')
        wait(1.5)


# --- 9 to 12. The tenant's side ------------------------------------------------------------------------

def tenant_signin():
    # Re-recording sends a code each time: clear the demo number's codes so the hourly limit doesn't stop it.
    phone = '256' + TENANT['phone'].replace(' ', '')[1:]
    artisan_php(f'echo App\\Models\\TenantLoginCode::where("destination", "{phone}")->delete();')
    sign_out()
    demo.prepare_device()
    with Clip('09-tenant-sign-in', 'How a tenant signs in') as c:
        c.say('Tenants use the same Primora app', 'Tenants use the same Primora app as landlords.')
        wait(1)
        tenant_sign_in(c)
        c.say('Signed in: the tenant sees their home page', 'The tenant is signed in, and sees what they owe and their unit.')
        wait(1.5)


def tenant_bills():
    launch_app()
    wait_for(tenant_home_visible, timeout=150)
    demo.prepare_device()
    with Clip('10-tenant-views-invoices', 'How a tenant views invoices') as c:
        c.say('Tap Bills', 'To see their invoices, the tenant taps Bills.')
        tap('Bills', contains=True, pause=2)
        c.say('Every invoice, with what is still owed', 'Every invoice is listed, with what is still owed on each.')
        wait(1)
        c.say('Tap one to see its details', 'Tap one to see its details.')
        app_tap(lambda n: 'Water bill' in n.label, pause=2.5)
        c.say('The PDF can be downloaded and shared', 'The invoice can be downloaded as a PDF, to keep or share.')
        wait(1.5)


def tenant_pay():
    # Tenants can pay by mobile money once Primora collects rent for the landlord (staff switch this on).
    artisan_php(f'App\\Models\\Landlord::where("contact_email", "{EMAIL}")->update(["collect_payments" => true]); echo "ok";')
    launch_app()
    wait_for(tenant_home_visible, timeout=150)
    demo.prepare_device()
    with Clip('11-tenant-pays', 'How a tenant pays') as c:
        c.say('On Home, tap Pay now', 'To pay, the tenant taps Pay now on the home page.')
        app_tap(lambda n: n.label in ('Pay now', 'Pay in advance'), pause=2)
        c.say('The amount owed is filled in', 'The amount they owe is filled in. They can change it.')
        wait(1)
        c.say('Check the mobile money number', 'Check the MTN or Airtel number to pay from, then tap Pay.')
        demo.app_tap(lambda n: (n.label.startswith('Pay UGX') or n.label == 'Send payment prompt') and not is_edit(n), pause=1.0)
        c.say('Approve the prompt with your mobile money PIN', 'A prompt comes up on the phone. Approve it with your mobile money PIN.')
        wait_for(lambda n: 'Payment received' in n.label or 'received' in n.label.lower(), timeout=60)
        c.say('Paid: the landlord is notified, and a receipt is ready', 'Payment received. The landlord is notified, and a receipt is ready.')
        wait(1.5)
        if demo.exists('Done'):
            tap('Done', pause=2)


def issue():
    launch_app()
    wait_for(tenant_home_visible, timeout=150)
    demo.prepare_device()
    with Clip('12-report-an-issue', 'Report an issue, and the reply') as c:
        c.say('Tenant: tap Issues, then Report', 'When something needs fixing, the tenant taps Issues, then Report.')
        tap('Issues', contains=True, pause=2)
        app_tap('Report', pause=2)
        c.say('Describe the problem', 'They give it a short title, and describe what is wrong.')
        demo.app_fill(lambda n: is_edit(n) and n.label.startswith('Title'), 'Leaking kitchen pipe')
        demo.app_fill(lambda n: is_edit(n) and 'What is wrong' in n.label, 'Water is leaking under the kitchen sink.')
        hide_keyboard()
        c.say('A photo helps (optional). Tap Send to landlord', 'A photo helps, but it is optional. Tap Send to landlord.')
        demo.app_tap(lambda n: n.label == 'Send to landlord' and not is_edit(n), pause=1.0)
        wait_for(lambda n: 'Leaking kitchen pipe' in n.label and not is_edit(n), timeout=40)
        c.say('The landlord is notified', 'The landlord is notified straight away.')
        with c.offscreen():
            sign_out()
            landlord_sign_in()
        c.say('Landlord: More, then Issues & repairs', 'On the landlord side, tap More, then Issues and repairs.')
        tap('More', contains=True, pause=1.2)
        app_tap('Issues & repairs', pause=2)
        c.say('Open the issue', 'Open the issue.')
        app_tap(lambda n: 'Leaking kitchen pipe' in n.label, pause=2.5)
        c.say('Set its status and write a reply', 'Set its status, for example In progress, and write a reply.')
        demo.choose(lambda n: n.label.startswith('Status'), 'In progress')
        demo.app_fill(lambda n: is_edit(n) and n.label.startswith('Note'), 'A plumber is coming on Friday.')
        hide_keyboard()
        c.say('Tap Send update', 'Tap Send update.')
        demo.app_tap(lambda n: n.label == 'Send update' and not is_edit(n), pause=1.0)
        wait_for(lambda n: 'plumber' in n.label.lower() and not is_edit(n), timeout=40)
        c.say('The tenant gets the reply', 'The tenant gets the reply.')
        with c.offscreen():
            sign_out()
            tenant_sign_in()
        c.say('Tenant: the update shows on the issue', 'On the tenant side, the update shows on the issue.')
        tap('Issues', contains=True, pause=2)
        app_tap(lambda n: 'Leaking kitchen pipe' in n.label, pause=2.5)
        wait(1.5)


CLIPS = {
    'signup': signup,
    'estate': estate,
    'units': units,
    'tenant': tenant,
    'lease': lease,
    'subscription': subscription,
    'invoices': invoices,
    'cash': cash_payment,
    'tenant-signin': tenant_signin,
    'tenant-bills': tenant_bills,
    'tenant-pay': tenant_pay,
    'issue': issue,
}


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--cleanup' in args:
        cleanup()
        sys.exit()
    for name in args or CLIPS:
        print(f'Recording {name}...')
        CLIPS[name]()
