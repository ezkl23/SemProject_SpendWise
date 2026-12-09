
from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import date
import json
from pathlib import Path

app = Flask(__name__)
app.secret_key = "spendwise-secret-key"

DATA_FILE = Path(__file__).with_name("spendwise_data.json")

CATEGORIES = [
    "Food",
    "Transportation",
    "Education",
    "Entertainment",
    "Others"
]


def load_data():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass

    return {
        "budget": 0,
        "expenses": [],
        "reset_mode": "manual",
        "last_reset_month": date.today().strftime("%Y-%m")
    }


data = load_data()


def save_data():
    DATA_FILE.write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )


def reset_budget():
    data["expenses"] = []
    data["last_reset_month"] = date.today().strftime("%Y-%m")
    save_data()


def check_monthly_reset():
    current_month = date.today().strftime("%Y-%m")

    if (
        data["reset_mode"] == "automatic"
        and data["last_reset_month"] != current_month
    ):
        reset_budget()


@app.before_request
def automatic_reset():
    check_monthly_reset()


@app.route("/")
def landing():
    return render_template("front.html")


@app.route("/dashboard")
def dashboard():

    budget = float(data["budget"])

    total_expenses = sum(
        float(expense["amount"])
        for expense in data["expenses"]
    )

    remaining = budget - total_expenses

    if budget > 0:
        percentage = (total_expenses / budget) * 100
    else:
        percentage = 0

    category_totals = {}

    for category in CATEGORIES:
        category_totals[category] = sum(
            float(expense["amount"])
            for expense in data["expenses"]
            if expense["category"] == category
        )

    return render_template(
        "body.html",
        budget=budget,
        total_expenses=total_expenses,
        remaining=remaining,
        expenses=data["expenses"],
        categories=CATEGORIES,
        category_totals=category_totals,
        percentage=percentage,
        reset_mode=data["reset_mode"]
    )


@app.route("/set-budget", methods=["POST"])
def set_budget():

    try:
        amount = float(request.form.get("budget", 0))

        if amount > 0:
            data["budget"] = amount
            save_data()
            flash("Budget updated successfully!")
        else:
            flash("Please enter a valid budget.")

    except (ValueError, TypeError):
        flash("Invalid budget amount.")

    return redirect(url_for("dashboard") + "#budget")


@app.route("/add-expense", methods=["POST"])
def add_expense():

    description = request.form.get("description", "").strip()
    category = request.form.get("category", "")
    expense_date = request.form.get("date", "")

    try:
        amount = float(request.form.get("amount", 0))

        if (
            description
            and category in CATEGORIES
            and amount > 0
            and expense_date
        ):

            data["expenses"].append({
                "description": description,
                "category": category,
                "amount": amount,
                "date": expense_date
            })

            save_data()
            flash("Expense added successfully!")

        else:
            flash("Please complete all fields correctly.")

    except (ValueError, TypeError):
        flash("Invalid expense amount.")

    return redirect(url_for("dashboard") + "#add-expense")


@app.route("/reset-mode", methods=["POST"])
def set_reset_mode():

    mode = request.form.get("reset_mode")

    if mode in ["manual", "automatic"]:

        data["reset_mode"] = mode
        data["last_reset_month"] = date.today().strftime("%Y-%m")

        save_data()

        flash("Budget restart preference saved!")

    return redirect(url_for("dashboard") + "#budget")


@app.route("/reset-budget", methods=["POST"])
def manual_reset():

    reset_budget()

    flash("Your budget has been restarted!")

    return redirect(url_for("dashboard") + "#budget")


if __name__ == "__main__":
    app.run(debug=True)
