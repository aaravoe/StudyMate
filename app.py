import os
import secrets
from datetime import datetime, date
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, Response
)

from services import csv_service, budget_service

# Initialize Flask application
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=86400 * 7,  # 7 days
)

# Initialize CSV storage files on startup
csv_service.init_storage()


# ---------------- CONTEXT PROCESSOR & CSRF ---------------- #

@app.before_request
def ensure_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)


@app.context_processor
def inject_global_vars():
    """Inject common variables into all templates."""
    meta = budget_service.get_meta_info()
    return {
        "csrf_token": session.get("csrf_token", ""),
        "currency": meta["currency"],
        "today_date": date.today().isoformat(),
        "current_month": date.today().strftime("%Y-%m"),
        "meta_categories": meta["categories"],
        "meta_income_sources": meta["income_sources"],
        "meta_category_groups": meta["category_groups"],
        "meta_needs": meta["needs_categories"],
        "meta_wants": meta["wants_categories"],
    }


def get_active_user_id():
    """Return the active user ID from session (for tests) or the default single-user workspace."""
    return session.get("user_id") or csv_service.get_default_user_id()


def verify_csrf():
    """Verify CSRF token from form or headers for state-changing requests."""
    token = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    expected = session.get("csrf_token")
    if not token or token != expected:
        return False
    return True


# ---------------- DASHBOARD & CORE PAGES ---------------- #

@app.route("/")
def index():
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    user_id = get_active_user_id()
    month = request.args.get("month", "").strip() or None
    if month == "all":
        month = None

    available_months = budget_service.get_available_months(user_id)
    summary = budget_service.get_dashboard_summary(user_id, month)

    return render_template(
        "dashboard.html",
        summary=summary,
        selected_month=month or "all",
        available_months=available_months,
    )


@app.route("/transactions")
def transactions():
    user_id = get_active_user_id()
    month = request.args.get("month", "").strip() or None
    type_filter = request.args.get("type", "").strip().lower() or None
    search_query = request.args.get("q", "").strip().lower() or None

    all_txs = csv_service.get_user_transactions(user_id)
    available_months = budget_service.get_available_months(user_id)

    # Filter logic
    filtered = all_txs
    if month and month != "all":
        filtered = [t for t in filtered if t["date"].startswith(month)]
    if type_filter and type_filter in ["income", "expense"]:
        filtered = [t for t in filtered if t["type"] == type_filter]
    if search_query:
        filtered = [
            t for t in filtered
            if search_query in t["category"].lower() or search_query in t["note"].lower() or search_query in t["date"]
        ]

    # Sort descending by date
    filtered = sorted(filtered, key=lambda x: (x["date"], x.get("id", "")), reverse=True)
    for t in filtered:
        t["amount_formatted"] = budget_service.format_money(t["amount"])

    return render_template(
        "transactions.html",
        transactions=filtered,
        selected_month=month or "all",
        selected_type=type_filter or "all",
        search_query=search_query or "",
        available_months=available_months,
        total_count=len(filtered),
    )


@app.route("/transactions/add", methods=["POST"])
def add_transaction():
    if not verify_csrf():
        flash("Invalid security token. Please try again.", "danger")
        return redirect(request.referrer or url_for("transactions"))

    user_id = get_active_user_id()
    tx_type = request.form.get("type", "").strip().lower()
    category = request.form.get("category", "").strip()
    custom_category = request.form.get("custom_category", "").strip()
    amount_raw = request.form.get("amount", "").strip().replace(",", "")
    date_str = request.form.get("date", "").strip()
    note = request.form.get("note", "").strip()

    if not date_str:
        date_str = date.today().isoformat()
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        flash("Invalid date format. Use YYYY-MM-DD.", "danger")
        return redirect(request.referrer or url_for("transactions"))

    if not tx_type or tx_type not in ["income", "expense"]:
        flash("Transaction type must be 'income' or 'expense'.", "danger")
        return redirect(request.referrer or url_for("transactions"))

    # Use custom category if selected or provided
    final_category = custom_category if (category == "__custom__" or not category) else category
    if not final_category:
        flash("Please specify a category or income source.", "danger")
        return redirect(request.referrer or url_for("transactions"))

    try:
        amount = float(amount_raw)
        if amount <= 0:
            flash("Amount must be greater than zero.", "danger")
            return redirect(request.referrer or url_for("transactions"))
        amount = round(amount, 2)
    except ValueError:
        flash("Please enter a valid numeric amount.", "danger")
        return redirect(request.referrer or url_for("transactions"))

    # Add transaction
    new_tx = csv_service.add_transaction(user_id, date_str, tx_type, final_category, amount, note)

    # Check budget thresholds if expense
    threshold_alert = None
    if tx_type == "expense":
        threshold_alert = budget_service.check_budget_threshold(user_id, final_category, date_str)

    msg = f"Recorded {tx_type} of {budget_service.format_money(amount)} under {final_category}."
    if threshold_alert and threshold_alert.get("warning"):
        flash(f"{msg} Notice: {threshold_alert['message']}", "warning")
    else:
        flash(msg, "success")

    return redirect(request.referrer or url_for("transactions"))


@app.route("/transactions/delete/<tx_id>", methods=["POST"])
def delete_transaction(tx_id):
    if not verify_csrf():
        flash("Security verification failed.", "danger")
        return redirect(request.referrer or url_for("transactions"))

    user_id = get_active_user_id()
    success = csv_service.delete_transaction(user_id, tx_id)
    if success:
        flash("Transaction successfully deleted.", "success")
    else:
        flash("Transaction not found or could not be removed.", "danger")

    return redirect(request.referrer or url_for("transactions"))


@app.route("/budgets", methods=["GET"])
def budgets():
    user_id = get_active_user_id()
    month = request.args.get("month", "").strip() or date.today().strftime("%Y-%m")
    cards = budget_service.get_budget_status_list(user_id, month)
    available_months = budget_service.get_available_months(user_id)

    return render_template(
        "budgets.html",
        budget_cards=cards,
        selected_month=month,
        available_months=available_months,
    )


@app.route("/budgets/set", methods=["POST"])
def set_budget():
    if not verify_csrf():
        flash("Security token mismatch.", "danger")
        return redirect(url_for("budgets"))

    user_id = get_active_user_id()
    category = request.form.get("category", "").strip()
    custom_category = request.form.get("custom_category", "").strip()
    limit_raw = request.form.get("limit_amount", "").strip().replace(",", "")

    final_category = custom_category if (category == "__custom__" or not category) else category
    if not final_category:
        flash("Please select or enter a category name.", "danger")
        return redirect(url_for("budgets"))

    try:
        limit = float(limit_raw)
        if limit <= 0:
            flash("Budget limit must be greater than zero.", "danger")
            return redirect(url_for("budgets"))
        limit = round(limit, 2)
    except ValueError:
        flash("Please enter a valid numeric budget limit.", "danger")
        return redirect(url_for("budgets"))

    csv_service.set_user_budget(user_id, final_category, limit)
    flash(f"Monthly budget for '{final_category}' set to {budget_service.format_money(limit)}.", "success")
    return redirect(url_for("budgets"))


@app.route("/budgets/delete/<path:category>", methods=["POST"])
def delete_budget(category):
    if not verify_csrf():
        flash("Security check failed.", "danger")
        return redirect(url_for("budgets"))

    user_id = get_active_user_id()
    csv_service.delete_user_budget(user_id, category)
    flash(f"Budget for '{category}' has been removed.", "success")
    return redirect(url_for("budgets"))


@app.route("/analysis")
def analysis():
    user_id = get_active_user_id()
    month = request.args.get("month", "").strip() or None
    if month == "all":
        month = None

    available_months = budget_service.get_available_months(user_id)
    analysis_data = budget_service.get_full_analysis(user_id, month)

    return render_template(
        "analysis.html",
        analysis=analysis_data,
        selected_month=month or "all",
        available_months=available_months,
    )


# ---------------- CSV MANAGEMENT ---------------- #

@app.route("/csv-data")
def csv_data():
    user_id = get_active_user_id()
    txs = csv_service.get_user_transactions(user_id)
    budgets = csv_service.get_user_budgets(user_id)

    return render_template(
        "csv_data.html",
        transactions=txs[:20],  # preview top 20
        total_tx_count=len(txs),
        budgets=budgets,
        total_budget_count=len(budgets),
    )


@app.route("/csv-data/export/transactions")
def export_transactions():
    user_id = get_active_user_id()
    csv_text = csv_service.export_transactions_csv(user_id)
    filename = f"transactions_{date.today().isoformat()}.csv"
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@app.route("/csv-data/export/budgets")
def export_budgets():
    user_id = get_active_user_id()
    csv_text = csv_service.export_budgets_csv(user_id)
    filename = f"budgets_{date.today().isoformat()}.csv"
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@app.route("/csv-data/import/transactions", methods=["POST"])
def import_transactions():
    if not verify_csrf():
        flash("Security token mismatch.", "danger")
        return redirect(url_for("csv_data"))

    if "file" not in request.files:
        flash("No file was uploaded.", "danger")
        return redirect(url_for("csv_data"))

    file = request.files["file"]
    if file.filename == "":
        flash("No file selected.", "danger")
        return redirect(url_for("csv_data"))

    if not file.filename.lower().endswith(".csv"):
        flash("Please upload a valid .csv file.", "danger")
        return redirect(url_for("csv_data"))

    mode = request.form.get("mode", "append")
    user_id = get_active_user_id()

    try:
        content = file.stream.read().decode("utf-8-sig", errors="replace")
        imported, errors = csv_service.import_transactions_csv(user_id, content, mode=mode)
        if imported > 0:
            flash(f"Successfully imported {imported} transaction(s).", "success")
        if errors:
            flash(f"Import notices ({len(errors)}): " + " | ".join(errors[:3]), "warning" if imported > 0 else "danger")
    except Exception as e:
        flash(f"Error processing CSV: {str(e)}", "danger")

    return redirect(url_for("csv_data"))


@app.route("/csv-data/import/budgets", methods=["POST"])
def import_budgets():
    if not verify_csrf():
        flash("Security token mismatch.", "danger")
        return redirect(url_for("csv_data"))

    if "file" not in request.files:
        flash("No file was uploaded.", "danger")
        return redirect(url_for("csv_data"))

    file = request.files["file"]
    if file.filename == "":
        flash("No file selected.", "danger")
        return redirect(url_for("csv_data"))

    if not file.filename.lower().endswith(".csv"):
        flash("Please upload a valid .csv file.", "danger")
        return redirect(url_for("csv_data"))

    mode = request.form.get("mode", "append")
    user_id = get_active_user_id()

    try:
        content = file.stream.read().decode("utf-8-sig", errors="replace")
        imported, errors = csv_service.import_budgets_csv(user_id, content, mode=mode)
        if imported > 0:
            flash(f"Successfully imported {imported} budget item(s).", "success")
        if errors:
            flash(f"Import notices: " + " | ".join(errors[:3]), "warning" if imported > 0 else "danger")
    except Exception as e:
        flash(f"Error processing CSV: {str(e)}", "danger")

    return redirect(url_for("csv_data"))


# ---------------- JSON API ENDPOINTS ---------------- #

@app.route("/api/dashboard-data")
def api_dashboard_data():
    user_id = get_active_user_id()
    month = request.args.get("month", "").strip() or None
    if month == "all":
        month = None
    summary = budget_service.get_dashboard_summary(user_id, month)
    return jsonify(summary)


@app.route("/api/analysis-data")
def api_analysis_data():
    user_id = get_active_user_id()
    month = request.args.get("month", "").strip() or None
    if month == "all":
        month = None
    data = budget_service.get_full_analysis(user_id, month)
    return jsonify(data)


@app.route("/api/transactions", methods=["POST"])
def api_add_transaction():
    if not verify_csrf():
        return jsonify({"success": False, "error": "Invalid CSRF token"}), 403

    user_id = get_active_user_id()
    data = request.get_json() or {}

    tx_type = data.get("type", "").strip().lower()
    category = data.get("category", "").strip()
    amount_raw = data.get("amount")
    date_str = data.get("date", "").strip() or date.today().isoformat()
    note = data.get("note", "").strip()

    if tx_type not in ["income", "expense"]:
        return jsonify({"success": False, "error": "Invalid type"}), 400
    if not category:
        return jsonify({"success": False, "error": "Category is required"}), 400

    try:
        amount = float(amount_raw)
        if amount <= 0:
            return jsonify({"success": False, "error": "Amount must be > 0"}), 400
        amount = round(amount, 2)
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid amount"}), 400

    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return jsonify({"success": False, "error": "Date format must be YYYY-MM-DD"}), 400

    new_tx = csv_service.add_transaction(user_id, date_str, tx_type, category, amount, note)

    warning_info = None
    if tx_type == "expense":
        warning_info = budget_service.check_budget_threshold(user_id, category, date_str)

    return jsonify({
        "success": True,
        "transaction": new_tx,
        "warning": warning_info,
        "amount_formatted": budget_service.format_money(amount)
    })


@app.route("/api/budgets", methods=["POST"])
def api_set_budget():
    if not verify_csrf():
        return jsonify({"success": False, "error": "Invalid CSRF token"}), 403

    user_id = get_active_user_id()
    data = request.get_json() or {}
    category = data.get("category", "").strip()
    limit_raw = data.get("limit_amount")

    if not category:
        return jsonify({"success": False, "error": "Category is required"}), 400
    try:
        limit = float(limit_raw)
        if limit <= 0:
            return jsonify({"success": False, "error": "Limit must be > 0"}), 400
        limit = round(limit, 2)
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid limit amount"}), 400

    res = csv_service.set_user_budget(user_id, category, limit)
    return jsonify({"success": True, "budgets": res})


# ---------------- ERROR HANDLERS ---------------- #

@app.errorhandler(404)
def not_found_error(error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_error(error):
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
