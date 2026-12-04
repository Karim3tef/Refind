from flask import Flask, render_template, request

app = Flask(__name__)   
CATEGORIES = ["Wallet", "Phone", "Keys", "ID card", "Bag", "Other"]
LOCATIONS = ["Library", "Cafeteria", "Building A", "Lab 3", "Main gate"]

FAKE_SIMILAR = [
    {"id": 1, "type": "lost", "title": "Black leather wallet", "location": "Library",
     "date": "Nov 24", "photo_url": None},
    {"id": 2, "type": "lost", "title": "Brown card holder", "location": "Main gate",
     "date": "Nov 21", "photo_url": None},
]

@app.route("/test/new", methods=["GET", "POST"])
def test_new():
    form, errors, saved, similar = {}, {}, None, []

    if request.method == "POST":
        form = request.form.to_dict()
        if not form.get("title", "").strip():
            errors["title"] = "Title is required"
        if not form.get("category"):
            errors["category"] = "Pick a category"
        if not form.get("location"):
            errors["location"] = "Pick a location"
        if len(form.get("hidden_details", "").strip()) < 10:
            errors["hidden_details"] = "Write at least 10 characters"

        if not errors:
            saved = {"type": form.get("type", "found"), "category": form["category"]}
            similar = FAKE_SIMILAR

    return render_template("posts/new.html", form=form, errors=errors,
                           categories=CATEGORIES, locations=LOCATIONS,
                           saved=saved, similar_posts=similar)

if __name__ == "__main__":
    app.run(debug=True)