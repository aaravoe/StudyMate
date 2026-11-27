from datetime import date, datetime

CURRENCY = "₹"

CATEGORY_GROUP = {
    "Rent": "Needs",
    "Groceries": "Needs",
    "Utilities": "Needs",
    "Transport": "Needs",
    "Health": "Needs",
    "Education": "Needs",
    "Dining Out": "Wants",
    "Entertainment": "Wants",
    "Shopping": "Wants",
    "Travel": "Wants",
    "Other": "Wants",
}
CATEGORIES = list(CATEGORY_GROUP.keys())
INCOME_SOURCES = ["Salary", "Pocket Money", "Freelance", "Gift", "Other"]

data = {"transactions": [], "budgets": {}}


def money(amount):
    return f"{CURRENCY}{amount:,.2f}"


def line(char="-", width=60):
    print(char * width)


def title(text):
    print()
    line("=")
    print(text.center(60))
    line("=")


def bar(percent, width=25):
    percent = max(0, min(percent, 100))
    filled = int(round(width * percent / 100))
    return "█" * filled + "░" * (width - filled)


def read_amount(prompt):
    while True:
        raw = input(prompt).strip().replace(",", "")
        try:
            value = float(raw)
            if value <= 0:
                print("  Amount must be greater than zero.")
                continue
            return round(value, 2)
        except ValueError:
            print("  Please enter a valid number.")


def read_date(prompt):
    while True:
        raw = input(prompt + " [YYYY-MM-DD, Enter = today]: ").strip()
        if raw == "":
            return date.today().isoformat()
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date().isoformat()
        except ValueError:
            print("  Invalid date. Use the format YYYY-MM-DD.")


def read_month(prompt):
    """Return 'YYYY-MM' or None for all time."""
    while True:
        raw = input(prompt + " [YYYY-MM, Enter = all time]: ").strip()
        if raw == "":
            return None
        try:
            datetime.strptime(raw, "%Y-%m")
            return raw
        except ValueError:
            print("  Invalid month. Use the format YYYY-MM.")


def pick_from_list(options, heading, allow_custom=False):
    print(heading)
    for i, name in enumerate(options, start=1):
        print(f"  {i}. {name}")
    if allow_custom:
        print(f"  {len(options) + 1}. (type a new one)")
    while True:
        raw = input("Choose a number: ").strip()
        if raw.isdigit():
            choice = int(raw)
            if 1 <= choice <= len(options):
                return options[choice - 1]
            if allow_custom and choice == len(options) + 1:
                custom = input("  Name: ").strip().title()
                if custom:
                    return custom
        print("  Invalid choice, try again.")


def filter_transactions(month=None):
    if month is None:
        return list(data["transactions"])
    return [t for t in data["transactions"] if t["date"].startswith(month)]


def sum_by_type(transactions, kind):
    return sum(t["amount"] for t in transactions if t["type"] == kind)


def sum_by_category(transactions):
    totals = {}
    for t in transactions:
        if t["type"] == "expense":
            totals[t["category"]] = totals.get(t["category"], 0) + t["amount"]
    return totals


def sum_by_group(category_totals):
    groups = {"Needs": 0.0, "Wants": 0.0}
    for category, amount in category_totals.items():
        group = CATEGORY_GROUP.get(category, "Wants")
        groups[group] += amount
    return groups


def add_income():
    title("ADD INCOME")
    source = pick_from_list(INCOME_SOURCES, "Source of income:", allow_custom=True)
    amount = read_amount("Amount: ")
    when = read_date("Date")
    note = input("Note (optional): ").strip()
    data["transactions"].append(
        {"date": when, "type": "income", "category": source, "amount": amount, "note": note}
    )
    print(f"\nAdded income of {money(amount)} from {source}.")


def add_expense():
    title("ADD EXPENSE")
    category = pick_from_list(CATEGORIES, "Category:", allow_custom=True)
    amount = read_amount("Amount: ")
    when = read_date("Date")
    note = input("Note (optional): ").strip()
    data["transactions"].append(
        {"date": when, "type": "expense", "category": category, "amount": amount, "note": note}
    )
    print(f"\nAdded expense of {money(amount)} under {category}.")

    limit = data["budgets"].get(category)
    if limit:
        month = when[:7]
        spent = sum_by_category(filter_transactions(month)).get(category, 0)
        if spent > limit:
            print(f"  ⚠ Over budget for {category} in {month}: {money(spent)} of {money(limit)}.")
        elif spent >= 0.8 * limit:
            print(f"  ⚠ {category} has used {spent / limit * 100:.0f}% of its {month} budget.")


def view_transactions():
    title("TRANSACTIONS")
    month = read_month("Month to view")
    items = sorted(filter_transactions(month), key=lambda t: t["date"])
    if not items:
        print("\nNo transactions found.")
        return
    print(f"\n{'#':<4}{'Date':<12}{'Type':<9}{'Category':<15}{'Amount':>12}  Note")
    line()
    for t in items:
        index = data["transactions"].index(t) + 1
        sign = "+" if t["type"] == "income" else "-"
        print(
            f"{index:<4}{t['date']:<12}{t['type']:<9}{t['category'][:14]:<15}"
            f"{sign + money(t['amount']):>12}  {t['note']}"
        )


def delete_transaction():
    view_transactions()
    if not data["transactions"]:
        return
    raw = input("\nEnter the # to delete (Enter to cancel): ").strip()
    if not raw.isdigit() or not (1 <= int(raw) <= len(data["transactions"])):
        print("Cancelled.")
        return
    removed = data["transactions"].pop(int(raw) - 1)
    print(f"Deleted: {removed['date']} {removed['category']} {money(removed['amount'])}")


def set_budget():
    title("SET MONTHLY CATEGORY BUDGET")
    category = pick_from_list(CATEGORIES, "Category:", allow_custom=True)
    current = data["budgets"].get(category)
    if current:
        print(f"Current budget for {category}: {money(current)}")
    limit = read_amount("New monthly limit: ")
    data["budgets"][category] = limit
    print(f"\nBudget for {category} set to {money(limit)} per month.")


def show_budgets():
    title("BUDGET STATUS")
    month = read_month("Month to check") or date.today().strftime("%Y-%m")
    if not data["budgets"]:
        print("\nNo budgets set yet. Use the 'Set budget' option first.")
        return
    spent_by_cat = sum_by_category(filter_transactions(month))
    print(f"\nMonth: {month}\n")
    for category, limit in sorted(data["budgets"].items()):
        spent = spent_by_cat.get(category, 0)
        pct = spent / limit * 100
        if pct > 100:
            status = "OVER BUDGET"
        elif pct >= 80:
            status = "Close to limit"
        else:
            status = "On track"
        print(f"{category:<15} {bar(pct)} {pct:5.0f}%  {status}")
        print(f"{'':<15} {money(spent)} of {money(limit)}")


def analyse():
    title("BUDGET ANALYSIS")
    month = read_month("Month to analyse")
    items = filter_transactions(month)
    if not items:
        print("\nNo data for that period yet.")
        return

    income = sum_by_type(items, "income")
    expenses = sum_by_type(items, "expense")
    balance = income - expenses
    label = month if month else "All time"

    print(f"\nPeriod: {label}")
    line()
    print(f"Total income   : {money(income)}")
    print(f"Total expenses : {money(expenses)}")
    print(f"Net balance    : {money(balance)}")
    if income > 0:
        print(f"Savings rate   : {balance / income * 100:.1f}%")

    cat_totals = sum_by_category(items)
    if cat_totals:
        print("\nSpending by category")
        line()
        ranked = sorted(cat_totals.items(), key=lambda pair: pair[1], reverse=True)
        for category, amount in ranked:
            pct = amount / expenses * 100
            print(f"{category:<15} {bar(pct)} {pct:5.1f}%  {money(amount)}")

        top_cat, top_amount = ranked[0]
        print(f"\nBiggest expense: {top_cat} ({money(top_amount)}, {top_amount / expenses * 100:.0f}% of spending).")

    if income > 0 and expenses > 0:
        groups = sum_by_group(cat_totals)
        needs_pct = groups["Needs"] / income * 100
        wants_pct = groups["Wants"] / income * 100
        save_pct = balance / income * 100
        print("\n50/30/20 rule check (share of income)")
        line()
        print(f"Needs   (target ≤ 50%): {needs_pct:6.1f}%  {'OK' if needs_pct <= 50 else 'High'}")
        print(f"Wants   (target ≤ 30%): {wants_pct:6.1f}%  {'OK' if wants_pct <= 30 else 'High'}")
        print(f"Savings (target ≥ 20%): {save_pct:6.1f}%  {'OK' if save_pct >= 20 else 'Low'}")

    if month is None:
        months = sorted({t["date"][:7] for t in items})
        if len(months) > 1:
            print("\nMonthly trend")
            line()
            print(f"{'Month':<10}{'Income':>14}{'Expenses':>14}{'Saved':>14}")
            for m in months:
                month_items = [t for t in items if t["date"].startswith(m)]
                inc = sum_by_type(month_items, "income")
                exp = sum_by_type(month_items, "expense")
                print(f"{m:<10}{money(inc):>14}{money(exp):>14}{money(inc - exp):>14}")

    print("\nInsights")
    line()
    tips = generate_tips(income, expenses, cat_totals)
    for tip in tips:
        print(f"• {tip}")


def generate_tips(income, expenses, cat_totals):
    tips = []
    if income == 0:
        tips.append("No income recorded for this period, so ratios can't be calculated.")
        return tips
    if expenses > income:
        tips.append(f"You spent {money(expenses - income)} more than you earned. Cut the largest categories first.")
    elif expenses > 0.9 * income:
        tips.append("You're spending over 90% of your income. Aim to keep at least 10-20% aside.")
    else:
        tips.append("Spending is under control. Consider moving the surplus into savings.")

    for category, limit in data["budgets"].items():
        spent = cat_totals.get(category, 0)
        if spent > limit:
            tips.append(f"{category} is over its budget by {money(spent - limit)}.")

    groups = sum_by_group(cat_totals)
    if groups["Wants"] / income > 0.30:
        tips.append("Wants (dining out, shopping, etc.) take more than 30% of income. This is the easiest area to trim.")
    return tips


def show_menu():
    title("BUDGET ANALYSER")
    print("  1. Add income")
    print("  2. Add expense")
    print("  3. View transactions")
    print("  4. Delete a transaction")
    print("  5. Set monthly category budget")
    print("  6. Check budget status")
    print("  7. Full analysis")
    print("  0. Exit")


def main():
    actions = {
        "1": add_income,
        "2": add_expense,
        "3": view_transactions,
        "4": delete_transaction,
        "5": set_budget,
        "6": show_budgets,
        "7": analyse,
    }
    while True:
        show_menu()
        choice = input("\nSelect an option: ").strip()
        if choice == "0":
            print("Goodbye!")
            break
        action = actions.get(choice)
        if action is None:
            print("Invalid option, please try again.")
            continue
        action()
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting.")
