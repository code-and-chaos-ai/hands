"""Password managers are denied by HOST, in every spelling; a path can never be a wall, so no path rule exists.
Pure policy: opens nothing. Pins the doors Sköll used (percent-encoded and doubled paths) and the log scrub."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import policy  # noqa: E402
import mcp_server as m  # noqa: E402

ok = True


def denied(u):
    try:
        policy.check_url(u, opening=True)
        return False
    except policy.Denied:
        return True


hosts = ["https://vault.zoho.com/x", "https://VAULT.ZOHO.COM./", "https://x.vault.zoho.eu/", "https://１password.com/",
         "https://vault.bitwarden.com/", "https://passwords.google.com/", "http://app.keeweb.info:1234/pm.html"]
h_ok = all(denied(u) for u in hosts)
ok &= h_ok
print(f"PW1: {'PASS' if h_ok else 'FAIL'} — every vault host form denied: {[(u, denied(u)) for u in hosts if not denied(u)] or 'all'}")

no_paths = "paths" not in policy.nav_policy() and not hasattr(policy, "PASSWORD_PATHS")
sw = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chrome", "extension", "sw.js"),
          encoding="utf-8").read()
no_paths &= "pol.paths" not in sw
ok &= no_paths
print(f"PW2: {'PASS' if no_paths else 'FAIL'} — no path-based deny rule exists in the engine or the extension")

notes = m._scrub("err at http:u:SECRET@h/x and https://a:SECRET@host/p?q=SECRET and http:/\\u:SECRET@h/")
s_ok = "SECRET" not in notes
ok &= s_ok
print(f"PW3: {'PASS' if s_ok else 'FAIL'} — free-text scrub: {notes!r}")

def refused(exe, app, title, cls="X"):
    try:
        policy.check_denied(exe, app, title, cls)
        return False
    except policy.Denied:
        return True


# PW4: the credential tools Windows ships (the stored-passwords backup wizard, user accounts and their passwords, the
# vault's own tool, certificates and keys, local security policy) are on the hard deny list by name
tools = ["credwiz.exe", "netplwiz.exe", "vaultcmd.exe", "certmgr.exe", "certutil.exe", "cipher.exe", "manage-bde.exe",
         "bdeunlock.exe", "lusrmgr.exe", "secpol.exe", "gpedit.exe"]
t_ok = all(refused(rf"C:\Windows\System32\{t}", t, "anything") for t in tools)
ok &= t_ok
print(f"PW4: {'PASS' if t_ok else 'FAIL'} — credential tools refused by name: "
      f"{[t for t in tools if not refused(rf'C:/Windows/System32/{t}', t, 'anything')] or 'all'}")

# PW5: a credentials page a system host shows (Control Panel / Explorer) is refused by its title; a window that only
# MENTIONS credentials in an ordinary program is not; a window whose whole title is the page's name always is; a window
# whose program can't be named fails closed
explorer = r"C:\Windows\explorer.exe"
notepad = r"C:\Windows\System32\notepad.exe"
cases = [
    (refused(explorer, "explorer.exe", "Credential Manager", "CabinetWClass"), True),
    (refused(explorer, "explorer.exe", "Windows Credentials - Control Panel", "CabinetWClass"), True),
    (refused(explorer, "explorer.exe", "Downloads", "CabinetWClass"), False),
    (refused(notepad, "notepad.exe", "notes on windows credentials.txt - Notepad", "Notepad"), False),
    (refused(notepad, "notepad.exe", "Credential Manager", "Notepad"), True),
    (refused("", "", "Web Credentials", "X"), True),
]
w_ok = all(got == want for got, want in cases)
ok &= w_ok
print(f"PW5: {'PASS' if w_ok else 'FAIL'} — the credentials-page title wall: {[c for c in cases if c[0] != c[1]] or 'all as meant'}")

print("SUMMARY PW1:%s PW2:%s PW3:%s PW4:%s PW5:%s" % tuple("PASS" if x else "FAIL"
                                                        for x in (h_ok, no_paths, s_ok, t_ok, w_ok)))
sys.exit(0 if ok else 1)
