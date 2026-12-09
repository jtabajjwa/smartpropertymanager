"""
The Primora how-to clips on the website (desktop). Same story, data and voice
as the phone clips (clips.py); run them in order the first time.

  python mobile/tool/demo_videos/web_clips.py              # all clips
  python mobile/tool/demo_videos/web_clips.py estate units # some clips

Needs the same local server and fake SMS provider as clips.py (see README.md).
The emulator isn't needed. Files are named web-01-…, web-02-… in the videos folder.
"""

import datetime
import json
import sys

import clips
from clips import COMPANY, NAME, EMAIL, PHONE, PASSWORD, ESTATE, DISTRICT, ADDRESS, UNITS, TENANT, RENT, DEPOSIT, artisan_php, demo_lease_php
from web_demo import BASE, Browser, WebClip

B: Browser | None = None


# --- Finding things on a page -------------------------------------------------------------------

def form(save_button: str):
    """The open pop-up form, found by its save button (so the page's own filters behind it don't match)."""
    return B.page.locator(f'form:has(button:text-is("{save_button}"))').first


def field(scope, label: str, tag: str = 'input'):
    """The first visible input (or select / textarea) after the label with this text."""
    return scope.locator(f'xpath=.//label[contains(normalize-space(.), "{label}")]/following::{tag}[not(@type="hidden")][1]').first


def pick(scope, placeholder: str, query: str, option: str):
    """A search picker: type a few letters, then click the matching result."""
    B.fill(scope.get_by_placeholder(placeholder).first, query)
    B.wait(1.2)
    B.click(B.page.locator('div.z-50 button:visible', has_text=option).first, pause=0.6)


def nav(link: str, pause: float = 1.5):
    """A link in the left-hand menu."""
    B.click(B.page.locator('aside a:visible', has_text=link).first, pause=0.3)
    B.page.wait_for_load_state('networkidle')
    B.wait(pause)


def dismiss_extras():
    """New accounts are offered a guided tour: say no for good (off camera)."""
    for text in ('Don’t offer tours again', "Don't offer tours again", 'No thanks'):
        loc = B.page.get_by_role('button', name=text)
        if loc.count() and loc.first.is_visible():
            loc.first.click()
            B.wait(0.5)
            return


# --- Signing in (off camera) --------------------------------------------------------------------

def landlord_session(path: str = '/dashboard'):
    """Signed in as the demo landlord, on `path`."""
    B.page.goto(path)
    if '/login' in B.page.url:
        B.page.fill('input[name=email]', EMAIL)
        B.page.fill('input[name=password]', PASSWORD)
        B.page.click('button[type=submit]')
        B.page.wait_for_load_state('networkidle')
        B.page.goto(path)
    B.page.wait_for_load_state('networkidle')
    dismiss_extras()
    B.page.goto(path)
    B.page.wait_for_load_state('networkidle')
    B.show_pointer()
    B.wait(0.8)


def tenant_sign_in(c: WebClip | None = None):
    say = c.say if c else (lambda *a: None)
    phone = '256' + TENANT['phone'].replace(' ', '')[1:]
    artisan_php(f'echo App\\Models\\TenantLoginCode::where("destination", "{phone}")->delete();')
    B.goto('/tenant/login')
    say('Tenants go to app.primoraproptech.com/tenant', 'Tenants sign in on the tenant portal: app dot primora proptech dot com, slash tenant.')
    say('Enter the phone number on your tenancy', 'They enter the phone number their landlord has for them, then tap Send me a code.')
    B.fill('input[name=identifier]', TENANT['phone'])
    B.click('button:has-text("Send me a code")', pause=0.5)
    B.page.wait_for_url('**/tenant/verify', timeout=60000)
    B.page.wait_for_load_state('networkidle')
    B.show_pointer()
    say('We text you a 6-digit code: enter it', 'We send a six digit code by SMS. No password is needed. Enter the code, and sign in.')
    B.fill('input[name=code]', clips.tenant_code())
    B.wait(0.8)
    if '/verify' in B.page.url:
        B.click('button:has-text("Sign in")', pause=0.5)
    B.page.wait_for_url(lambda u: '/verify' not in u and '/login' not in u, timeout=60000)
    B.page.wait_for_load_state('networkidle')
    B.show_pointer()


# --- 1. Sign up ---------------------------------------------------------------------------------

def signup():
    clips.cleanup()
    B.new_context()
    B.goto('/signup')
    with WebClip('web-01-sign-up', 'Sign up for an account', B) as c:
        c.say('Go to app.primoraproptech.com/signup', 'To create your Primora account, go to app dot primora proptech dot com, slash sign up.')
        B.wait(1)
        c.say('Step 1: your company or landlord name', 'Step one. Enter your company name, or your own name if you are an individual landlord. Then click Continue.')
        B.fill('input[name=company_name]', COMPANY)
        B.click('button:visible:has-text("Continue")', pause=1.0)
        c.say('Step 2: your name, email and phone number', 'Step two. Enter your name, your email address and your phone number. You will use the email to sign in.')
        B.fill('input[name=name]', NAME)
        B.fill('input[name=email]', EMAIL)
        B.fill('input[placeholder="772 123456"]', PHONE)
        B.click('button:visible:has-text("Continue")', pause=1.0)
        c.say('Step 3: choose a password', 'Step three. Choose a password, and type it again to confirm it.')
        B.fill('input[name=password]', PASSWORD)
        B.fill('input[name=password_confirmation]', PASSWORD)
        c.say('Agree to the Terms and Privacy Policy', 'Tick the box to agree to the Terms of Service and the Privacy Policy.')
        B.tick('input[name=terms]')
        c.say('Click Create account', 'Click Create account.')
        B.click('button:has-text("Create account")', pause=0.5)
        B.page.wait_for_url('**/email/verify**', timeout=90000)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        c.say('We email you a link to confirm your address', 'Your account is created. We send you an email with a link to confirm your address.')
        link = artisan_php(f'''
            $u = App\\Models\\User::where("email", "{EMAIL}")->firstOrFail();
            echo Illuminate\\Support\\Facades\\URL::temporarySignedRoute("verification.verify", now()->addHour(), ["id" => $u->id, "hash" => sha1($u->email)]);
        ''', app_url=BASE).splitlines()[-1]
        c.say('Open the email and click the link', 'Open that email and click the link. Your email address is confirmed, and your dashboard opens.')
        B.page.goto(link)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        B.wait(1.5)
        c.say("You're in: your dashboard is ready", 'You are in. Your dashboard is ready, and you can start adding your estates.')
        B.wait(1.5)
    dismiss_extras()


# --- 2 to 5. Setting up ---------------------------------------------------------------------------

def estate():
    landlord_session('/dashboard')
    with WebClip('web-02-add-an-estate', 'Add an estate', B) as c:
        c.say('In the menu, click Estates', 'To add an estate, click Estates in the menu on the left.')
        nav('Estates')
        c.say('Click Add Estate', 'Click Add Estate.')
        B.click('button:has-text("Add Estate")', pause=1.2)
        f = form('Save Estate')
        c.say('Give the estate a name', 'Give the estate a name, for example Acacia Court. A description and a photo are optional.')
        B.fill(f.locator('input[name=name]'), ESTATE)
        c.say('Add the address and district', 'Add the address, and choose the district.')
        B.fill(f.locator('input[name=address]'), ADDRESS)
        B.choose(f.locator('select[name=district]'), DISTRICT)
        c.say('Click Save Estate', 'Click Save Estate.')
        B.click(f.locator('button:text-is("Save Estate")'), pause=1.0)
        B.page.wait_for_load_state('networkidle')
        B.page.locator('td, a, p', has_text=ESTATE).first.wait_for(timeout=30000)
        B.show_pointer()
        c.say(f'{ESTATE} is added. Next, add its units', f'{ESTATE} is added to your estates. Next, add its units.')
        B.wait(1.5)


def units():
    landlord_session('/dashboard')
    with WebClip('web-03-add-units', 'Add units to an estate', B) as c:
        c.say('In the menu, click Units', 'To add units, click Units in the menu.')
        nav('Units')
        for i, (unit, description) in enumerate(UNITS):
            if i == 0:
                c.say('Click Add Unit', 'Click Add Unit.')
            else:
                c.say('Add the next unit the same way', 'Add the next unit the same way.')
            B.click('button:has-text("Add Unit")', pause=1.2)
            f = form('Save Unit')
            if i == 0:
                c.say('Enter the unit name and a description', 'Enter the unit name or number, for example A 1, and a short description.')
            B.fill(f.locator('input[name=name]'), unit)
            B.fill(f.locator('textarea[name=description]'), description)
            if i == 0:
                c.say('A new unit is Vacant. Choose its estate', 'A new unit starts as vacant. Choose the estate it belongs to.')
            pick(f, 'Search estates...', ESTATE[:4], ESTATE)
            if i == 0:
                c.say('Click Save Unit', 'Click Save Unit.')
            B.click(f.locator('button:text-is("Save Unit")'), pause=1.0)
            B.page.wait_for_load_state('networkidle')
            B.page.locator('td, p, span', has_text=unit).first.wait_for(timeout=30000)
            B.show_pointer()
            B.wait(1)
        c.say(f'Both units are listed under {ESTATE}', f'Both units are now listed under {ESTATE}, ready to be let.')
        B.wait(1.5)


def tenant():
    landlord_session('/dashboard')
    t = TENANT
    with WebClip('web-04-add-a-tenant', 'Add a tenant', B) as c:
        c.say('In the menu, click Tenants, then Add Tenant', 'To add a tenant, click Tenants in the menu, then Add Tenant.')
        nav('Tenants', pause=0.8)
        B.click('button:has-text("Add Tenant")', pause=1.2)
        f = form('Save Tenant')
        c.say("Enter the tenant's name and contacts", 'Enter the full name of the tenant, their email address and phone number.')
        B.fill(f.locator('input[name=name]'), t['name'])
        B.fill(f.locator('input[name=email]'), t['email'])
        B.fill(field(f, 'Primary Phone'), t['phone'][1:])
        c.say('Their ID: type and number', 'Choose the type of ID, and enter its number.')
        B.choose(f.locator('select[name=id_type]'), 'National ID')
        B.fill(f.locator('input[name=id_number]'), t['id_number'])
        c.say('Someone to call in an emergency', 'Add an emergency contact: their name, how they are related, and their phone number.')
        B.fill(f.locator('input[name=emergency_contact_name]'), t['kin'])
        B.choose(f.locator('select[name=emergency_contact_relationship]'), 'Family')
        B.fill(field(f, 'Contact Phone'), t['kin_phone'][1:])
        c.say('Click Save Tenant', 'Click Save Tenant.')
        B.click(f.locator('button:text-is("Save Tenant")'), pause=1.0)
        B.page.wait_for_load_state('networkidle')
        B.page.locator('td, a, p', has_text=t['name']).first.wait_for(timeout=30000)
        B.show_pointer()
        c.say(f"{t['name']} is added to your tenants", f"{t['name']} is added to your tenants. Next, give them a lease.")
        B.wait(1.5)


def lease():
    landlord_session('/dashboard')
    with WebClip('web-05-add-a-lease', 'Add a lease', B) as c:
        c.say('In the menu, click Leases, then Add Lease', 'To start a lease, click Leases in the menu, then Add Lease.')
        nav('Leases', pause=0.8)
        dismiss_extras()
        B.click('button:has-text("Add Lease")', pause=1.2)
        f = form('Save Lease')
        c.say('Choose the tenant and a vacant unit', 'Choose the tenant, then one of your vacant units.')
        pick(f, 'Search tenants...', TENANT['name'].split()[0], TENANT['name'])
        pick(f, 'Search available units...', UNITS[0][0], UNITS[0][0])
        c.say('Set the start date', 'Set the date the lease starts. An end date is optional.')
        B.move_to(f.locator('input[name=start_date]'))
        f.locator('input[name=start_date]').fill(datetime.date.today().isoformat())
        B.wait(0.8)
        c.say('Enter the rent and how often it is paid', 'Enter the rent, and how often it is paid. Monthly is the default.')
        B.fill(field(f, 'Rent Amount'), RENT)
        c.say('The deposit, and how many months are paid upfront', 'Add the security deposit, and how many months the tenant pays upfront.')
        B.fill(field(f, 'Security Deposit'), DEPOSIT)
        c.say('Click Save Lease', 'Click Save Lease. Primora raises the first invoices straight away.')
        B.click(f.locator('button:text-is("Save Lease")'), pause=1.0)
        B.page.wait_for_load_state('networkidle')
        B.page.locator('td, a, p', has_text=TENANT['name']).first.wait_for(timeout=30000)
        B.show_pointer()
        c.say('The lease is active and its first invoices are raised', 'The lease is now active, and its first invoices are raised for the tenant.')
        B.wait(1.5)


# --- 6 to 8. Money ---------------------------------------------------------------------------------

def subscription():
    landlord_session('/dashboard')
    with WebClip('web-06-pay-for-your-plan', 'Pay for your Primora plan', B) as c:
        c.say('In the menu, click Subscription', 'To pay for your Primora plan, click Subscription in the menu.')
        nav('Subscription')
        c.say('Choose how often to pay', 'Choose how often you want to pay: monthly, quarterly or annually.')
        B.click('label:has(input[name=cycle][value=quarterly])', pause=1.0)
        B.click('label:has(input[name=cycle][value=monthly])', pause=0.8)
        c.say('Choose your plan', 'Choose the plan that suits you.')
        B.click(B.page.locator('label:has(input[name=plan_id])').first, pause=0.8)
        c.say('Check the mobile money number, then send the request', 'Check the MTN or Airtel number to pay from, then click Send payment request.')
        B.move_to('input[name=phone]')
        B.click('button:has-text("Send payment request")', pause=1.0)
        c.say('Approve the prompt on your phone with your PIN', 'A payment prompt goes to that phone. Approve it with your mobile money PIN.')
        B.page.get_by_text('Payment received', exact=False).first.wait_for(timeout=90000)
        B.show_pointer()
        c.say('Payment received: your plan is paid', 'Payment received. Your plan is now paid, and the date it runs to is shown.')
        B.wait(2)


def invoices():
    landlord_session('/dashboard')
    with WebClip('web-07-how-invoices-are-raised', 'How invoices are raised', B) as c:
        c.say('In the menu, click Invoices', 'Let us see how invoices are raised. Click Invoices in the menu.')
        nav('Invoices')
        dismiss_extras()
        c.say('Starting a lease raised its first invoices', 'When you started the lease, Primora raised its first invoices: the rent, and the security deposit.')
        B.move_to(B.page.locator('td', has_text='rent').first)
        B.wait(1)
        c.say('After that, rent is invoiced on each due date', 'After that, you do nothing. Primora raises the next rent invoice automatically, on each due date.')
        demo_lease_php('$i = app(App\\Services\\InvoicingService::class)->createRecurringInvoice($lease); return $i->number;')
        B.page.reload(wait_until='networkidle')
        B.show_pointer()
        B.wait(1)
        c.say("Here is the next month's rent, raised for you", "Here is the next month's rent, raised for you, and the tenant is notified.")
        B.move_to(B.page.locator('td', has_text='Rent —').first)
        B.wait(1)
        c.say('For other bills, click Add Invoice', 'For other bills, like water or a service charge, click Add Invoice.')
        B.click('button:has-text("Add Invoice")', pause=1.2)
        f = form('Save Invoice')
        c.say('Choose the lease and the type of bill', 'Choose the lease, and the type of bill.')
        pick(f, 'Search leases...', TENANT['name'].split()[0], TENANT['name'])
        B.choose(f.locator('select[name=type]'), 'Utility')
        c.say('Give it a title, dates and an amount', 'Give it a title, set the invoice date and due date, and enter the amount.')
        B.fill(f.locator('input[name=title]'), 'Water bill, December')
        today = datetime.date.today()
        for name, day in (('invoice_date', today), ('due_date', today + datetime.timedelta(days=7))):
            B.move_to(f.locator(f'input[name={name}]'))
            f.locator(f'input[name={name}]').fill(day.isoformat())
            B.wait(0.5)
        B.fill(field(f, 'Amount'), '45000')
        c.say('Click Save Invoice', 'Click Save Invoice. You can also text or email it to the tenant.')
        B.click(f.locator('button:text-is("Save Invoice")'), pause=1.0)
        B.page.wait_for_load_state('networkidle')
        B.page.locator('td, a, p', has_text='Water bill').first.wait_for(timeout=30000)
        B.show_pointer()
        c.say("The bill is added to the tenant's invoices", "The water bill is added to the tenant's invoices.")
        B.move_to(B.page.locator('td', has_text='Water bill').first)
        B.wait(1.5)


def cash_payment():
    landlord_session('/dashboard')
    with WebClip('web-08-record-a-cash-payment', 'Record a cash payment', B) as c:
        c.say('In the menu, click Payments, then Add Payment', 'When a tenant pays you in cash, click Payments in the menu, then Add Payment.')
        nav('Payments', pause=0.8)
        dismiss_extras()
        B.click('button:has-text("Add Payment")', pause=1.2)
        f = form('Save Payment')
        c.say('Choose who paid, and the amount', 'Choose who paid, and enter the amount you received.')
        pick(f, 'Search tenants...', TENANT['name'].split()[0], TENANT['name'])
        B.fill(field(f, 'Amount'), RENT)
        c.say('The date, and Payment method: Cash', 'Set the date you received it, and under Payment Method, choose Cash.')
        B.move_to(f.locator('input[name=payment_date]'))
        f.locator('input[name=payment_date]').fill(datetime.date.today().isoformat())
        B.wait(0.5)
        B.choose(f.locator('select[name=payment_method]'), 'Cash')
        c.say('It pays their oldest unpaid invoices first', 'Primora uses it to pay their oldest unpaid invoices first. Anything extra is kept as credit.')
        B.move_to(f.locator('label[for=apply_to_invoices], input#apply_to_invoices').first)
        B.wait(0.8)
        c.say('Click Save Payment', 'Click Save Payment.')
        B.click(f.locator('button:text-is("Save Payment")'), pause=1.0)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        B.wait(1)
        c.say('Recorded: download or share the receipt', 'The payment is recorded against their invoices, and you can download or share the receipt.')
        receipt = B.page.locator('a:visible', has_text='Receipt').first
        if receipt.count():
            B.move_to(receipt)
        B.wait(1.5)


# --- 9 to 12. The tenant's side -----------------------------------------------------------------

def tenant_signin():
    B.new_context()
    B.goto('/tenant/login')
    with WebClip('web-09-tenant-sign-in', 'How a tenant signs in', B) as c:
        tenant_sign_in(c)
        c.say('Signed in: the tenant sees their home page', 'The tenant is signed in, and sees what they owe, their lease and any issues.')
        B.wait(2)


def tenant_bills():
    B.goto('/tenant')
    with WebClip('web-10-tenant-views-invoices', 'How a tenant views invoices', B) as c:
        c.say('Click Invoices', 'To see their invoices, the tenant clicks Invoices.')
        B.click(B.page.locator('a:visible', has_text='Invoices').first, pause=0.3)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        c.say('Every invoice, with what is still owed', 'Every invoice is listed, with what is still owed on each.')
        B.wait(1)
        c.say('Download any invoice as a PDF', 'Any invoice can be downloaded as a PDF, to keep or share.')
        B.move_to(B.page.locator('a:visible', has_text='PDF').first)
        B.wait(1.5)


def tenant_pay():
    artisan_php(f'App\\Models\\Landlord::where("contact_email", "{EMAIL}")->update(["collect_payments" => true]); echo "ok";')
    B.goto('/tenant')
    with WebClip('web-11-tenant-pays', 'How a tenant pays', B) as c:
        c.say('Click Pay now', 'To pay, the tenant clicks Pay now.')
        B.click(B.page.locator('a:visible', has_text='Pay now').first, pause=0.3)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        c.say('Choose what to pay for; the amount is filled in', 'They choose what they are paying for, and the amount is filled in. They can change it.')
        B.click(B.page.locator('label:has(input[name=target])').first, pause=0.8)
        c.say('Enter the mobile money number, then send the request', 'They enter the MTN or Airtel number to pay from, and click Send payment request.')
        B.fill('input[name=phone]', TENANT['phone'])
        B.click('button:has-text("Send payment request")', pause=1.0)
        c.say('Approve the prompt with your mobile money PIN', 'A prompt comes up on the phone. Approve it with your mobile money PIN.')
        B.page.get_by_text('received', exact=False).first.wait_for(timeout=90000)
        B.show_pointer()
        c.say('Paid: the landlord is notified, and a receipt is ready', 'Payment received. The landlord is notified, and a receipt is ready.')
        B.wait(2)


def issue():
    B.goto('/tenant')
    with WebClip('web-12-report-an-issue', 'Report an issue, and the reply', B) as c:
        c.say('Tenant: click Report an issue', 'When something needs fixing, the tenant clicks Report an issue.')
        B.click(B.page.locator('a:visible', has_text='Report an issue').first, pause=0.3)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        c.say('Describe the problem', 'They choose what kind of issue it is, give it a title, and describe what is wrong.')
        B.click(B.page.locator('label:has(input[name=category])').first, pause=0.5)
        B.fill('input[name=title]', 'Leaking kitchen pipe')
        B.fill('textarea[name=description]', 'Water is leaking under the kitchen sink.')
        c.say('A photo helps (optional). Click Send to my landlord', 'A photo helps, but it is optional. Click Send to my landlord.')
        B.click('button:has-text("Send to my landlord")', pause=1.0)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        c.say('The landlord is notified', 'The landlord is notified straight away.')
        with c.offscreen():
            B.new_context()
            landlord_session('/dashboard')
        c.say('Landlord: click Tenant Issues in the menu', 'On the landlord side, click Tenant Issues in the menu.')
        nav('Tenant Issues')
        c.say('Open the issue', 'Open the issue.')
        B.click(B.page.locator('a:visible', has_text='Leaking kitchen pipe').first, pause=0.3)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        c.say('Set its status and write a reply', 'Set its status, for example In progress, and write a reply.')
        B.choose('select[name=status]', 'In progress')
        B.fill('textarea[name=note]', 'A plumber is coming on Friday.')
        c.say('Click Save update', 'Click Save update.')
        B.click('button:has-text("Save update")', pause=1.0)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        c.say('The tenant gets the reply', 'The tenant gets the reply.')
        with c.offscreen():
            B.new_context()
            B.goto('/tenant/login')
            tenant_sign_in()
        c.say('Tenant: the update shows on the issue', 'On the tenant side, the update shows on the issue.')
        B.click(B.page.locator('a:visible', has_text='Leaking kitchen pipe').first, pause=0.3)
        B.page.wait_for_load_state('networkidle')
        B.show_pointer()
        B.wait(2)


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
    B = Browser()
    try:
        for name in sys.argv[1:] or CLIPS:
            print(f'Recording {name}...', flush=True)
            CLIPS[name]()
    finally:
        B.close()
