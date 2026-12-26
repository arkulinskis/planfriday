"""Page addresses: #name/arg1/arg2 -> a page Form (open_form), with sign-in rules. Same addresses as the old
JavaScript app, so links people have shared keep working (#p/<token> is the party link).

    PAGES[name] = (who may open it, browser-tab title)   who: None = anyone, "guest" = signed out only, "user", "admin"
    NAV = the main menu (header + phone tab bar, signed-in people): (page, label, icon). At most 4.
New page: add it to PAGES, to _form() and (if it belongs in the menu) to NAV.
"""
import anvil
import anvil.js
from anvil.js import window

from . import state

PAGES = {
    "landing": (None, "Plan a weekend dinner party"),
    "catalogue": (None, "The catalogue"),
    "auth": ("guest", "Sign in"),
    "home": ("user", "Your weekend"),
    "new": ("user", "Host a party"),
    "edit": ("user", "Edit your party"),
    "p": (None, "Party"),
    "sheet": (None, "Order sheet"),
    "kitchen": ("user", "Cooking times"),
    "kit": (None, "Party kit"),
    "ladle": (None, "Your turn to host"),
    "book": ("user", "Your dinner book"),
    "cards": ("user", "Table cards"),
    "profile": ("user", "Your profile"),
    "admin": ("admin", "Admin"),
}
NAV = [("home", "Weekend", "calendar"), ("catalogue", "Catalogue", "grid"), ("new", "Host", "plus")]
APP_NAME = "Plan Friday"
_r: dict = {"after": "", "listening": False, "page": None}


def _form(name):
    """The page's Form class (imported when first needed, so start-up stays quick)."""
    if name == "landing":
        from .Pages.Landing import Landing
        return Landing
    if name == "catalogue":
        from .Pages.Catalogue import Catalogue
        return Catalogue
    if name == "auth":
        from .Pages.Auth import Auth
        return Auth
    if name == "home":
        from .Pages.Home import Home
        return Home
    if name in ("new", "edit"):
        from .Pages.Plan import Plan
        return Plan
    if name == "p":
        from .Pages.Party import Party
        return Party
    if name == "sheet":
        from .Pages.Sheet import Sheet
        return Sheet
    if name == "profile":
        from .Pages.Profile import Profile
        return Profile
    if name == "kitchen":
        from .Pages.Kitchen import Kitchen
        return Kitchen
    if name == "kit":
        from .Pages.Kit import Kit
        return Kit
    if name == "ladle":
        from .Pages.Ladle import Ladle
        return Ladle
    if name == "book":
        from .Pages.Book import Book
        return Book
    if name == "cards":
        from .Pages.Cards import Cards
        return Cards
    from .Pages.Admin import Admin
    return Admin


def parse(hash_text):
    h = (hash_text or "").lstrip("#").lstrip("!").lstrip("/").split("?")[0]
    parts = [window.decodeURIComponent(p) for p in h.split("/") if p]
    return (parts[0] if parts else ""), parts[1:]


def href(name, *args):
    """'#name/arg1/arg2' with every part URL-encoded (row ids contain brackets and commas)."""
    return "#" + "/".join([name] + [window.encodeURIComponent(str(a)) for a in args if a not in (None, "")])


def home_page():
    return "home" if state.me() else "landing"


def current():
    return _r["page"]


def show():
    """Open the page for the current address."""
    name, args = parse(window.location.hash)
    if name not in PAGES:
        name, args = home_page(), []
    who = PAGES[name][0]
    if who == "guest" and state.me():
        name, args = "home", []
    elif who in ("user", "admin") and not state.me():
        _r["after"] = window.location.hash
        name, args = "auth", []
    elif who == "admin" and not state.is_admin():
        state.toast("That page is for admins only.", "error")
        name, args = "home", []
    window.document.title = PAGES[name][1] + " · " + APP_NAME
    window.UI_READY = False
    _r["page"] = name
    page = _form(name)(args=args, page=name) if name in ("new", "edit") else _form(name)(args=args)
    anvil.open_form(page)
    shell = getattr(page, "layout", None)
    if shell is not None and hasattr(shell, "refresh"):
        shell.refresh(name)  # Anvil reuses the layout between pages: tell it who is signed in and which page is open
    if not getattr(page, "keep_scroll", False):
        window.scrollTo(0, 0)
    window.UI_READY = True  # tests and screenshots wait for this


def go(name, *args):
    """Go to a page. Same address again = reload the page."""
    target = href(name, *args)
    if window.location.hash == target:
        show()
    else:
        window.location.hash = target


def replace(name, *args):
    """Change the address without opening anything (a page that switches its own view)."""
    window.history.replaceState(None, "", href(name, *args))


def after_sign_in():
    """Where to go once someone signs in: the page they were heading for, or home."""
    target = _r["after"]
    _r["after"] = ""
    if target and target != window.location.hash:
        window.location.hash = target
    else:
        go("home")


def remember_after(target):
    _r["after"] = target


def _on_hash(event):
    show()


def start():
    if not _r["listening"]:
        window.addEventListener("hashchange", anvil.js.report_exceptions(_on_hash))
        _r["listening"] = True
    show()
