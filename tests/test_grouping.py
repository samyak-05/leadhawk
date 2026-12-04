from agent.steps.finder import group_into_businesses

fake = [
    {"title": "Raj Mobile Repair", "website": "https://www.rajmobile.in",
     "address": "Karol Bagh", "ratingCount": 120, "city": "Delhi NCR"},
    {"title": "Raj Mobile Repair - Saket", "website": "rajmobile.in/saket",
     "address": "Saket", "ratingCount": 80, "city": "Delhi NCR"},
    {"title": "Ifix It Services", "website": "https://facebook.com/ifixit",
     "address": "Noida", "ratingCount": 30, "city": "Delhi NCR"},
    {"title": "Sharma Electronics", "website": "https://facebook.com/sharma",
     "address": "Lajpat", "ratingCount": 15, "city": "Delhi NCR"},
]

for b in group_into_businesses(fake):
    print(b["name"], "| branches:", b["branch_count"], "| reviews:", b["review_count"])