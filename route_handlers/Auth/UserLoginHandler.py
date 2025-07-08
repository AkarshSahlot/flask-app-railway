from flask import render_template, request, redirect, make_response, session
import logging
import cloud
from cloud.authenticate.firebase_auth import login_user as firebase_login  # Firebase import

class UserLoginHandler:
    @staticmethod
    def get():
        session.pop('user', None)
        return render_template("userlogin.html", user=None, error=None)

    @staticmethod
    def post():
        user = request.form.get('email')
        password = request.form.get('password')
        logging.info(user)
        logging.info(password)

        # Try Firebase auth
        try:
            firebase_user = firebase_login(user, password)
            logging.info("✅ Firebase authentication succeeded")
            session['user'] = user
            return redirect('/save')
        except Exception as e:
            logging.warning(f"⚠️ Firebase auth failed: {e}")

        # Fallback to cloud auth
        if cloud.authenticate.user.authenticate_user(user, password):
            logging.info("✅ Cloud authentication succeeded")
            session['user'] = user
            return redirect('/save')
        else:
            logging.warning("❌ Authentication failed for both Firebase and Cloud")
            return render_template("userlogin.html", user=None, error="Invalid email or password")
