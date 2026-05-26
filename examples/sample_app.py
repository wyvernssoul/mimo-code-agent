"""
Sample Flask API with intentional issues for demo purposes.
Run: mimo_agent.py review examples/sample_app.py
"""

from flask import Flask, request, jsonify
import sqlite3
import os

app = Flask(__name__)
SECRET_KEY = "super_secret_key_123"  # Issue: hardcoded secret


def get_db():
    conn = sqlite3.connect("app.db")
    return conn


@app.route("/api/users", methods=["GET"])
def get_users():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    return jsonify(users)


@app.route("/api/users", methods=["POST"])
def create_user():
    data = request.json
    username = data.get("username")
    password = data.get("password")

    db = get_db()
    cursor = db.cursor()
    # Issue: SQL injection vulnerability
    query = f"INSERT INTO users (username, password) VALUES ('{username}', '{password}')"
    cursor.execute(query)
    db.commit()

    return jsonify({"message": "User created"}), 201


@app.route("/api/users/<user_id>", methods=["GET"])
def get_user(user_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
    user = cursor.fetchone()
    if user:
        return jsonify(user)
    return jsonify({"error": "Not found"}), 404


@app.route("/api/admin/delete", methods=["DELETE"])
def delete_user():
    # Issue: no authentication check
    user_id = request.args.get("id")
    db = get_db()
    cursor = db.cursor()
    cursor.execute(f"DELETE FROM users WHERE id = {user_id}")
    db.commit()
    return jsonify({"message": "Deleted"})


if __name__ == "__main__":
    # Issue: debug mode enabled in production
    app.run(debug=True, host="0.0.0.0", port=5000)
