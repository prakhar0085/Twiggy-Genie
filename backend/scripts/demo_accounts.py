"""Accounts anyone may use to try the app. The password is public on purpose.

Seeding again restores their profiles and empties their carts, so one visitor's
changes do not stay for the next.
"""

from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import Cart, Profile, User
from app.domain.cities import CITIES

PASSWORD = "GenieDemo2026"
# email: (city, diet, allergens, usual budget)
ACCOUNTS = {
    "demo-veg@example.com": ("Bengaluru", "veg", ["peanut"], 500),
    "demo-jain@example.com": ("Delhi", "jain", ["gluten"], 600),
    "demo-nonveg@example.com": ("Mumbai", "nonveg", ["shellfish"], 800),
}


def ensure_demo_accounts(engine: Engine) -> int:
    with Session(engine) as db, db.begin():
        for email, (city, diet, allergens, budget) in ACCOUNTS.items():
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(email=email)
                db.add(user)
            user.password_hash = hash_password(PASSWORD)
            lat, lng = CITIES[city]
            profile = user.profile or Profile()
            profile.city, profile.lat, profile.lng = city, lat, lng
            profile.diet, profile.allergens, profile.default_budget = diet, allergens, budget
            profile.address_line = ""
            user.profile = profile
            db.flush()
            db.execute(delete(Cart).where(Cart.user_id == user.id))
    return len(ACCOUNTS)
