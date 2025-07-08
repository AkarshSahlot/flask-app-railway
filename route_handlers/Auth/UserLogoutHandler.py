from flask import redirect, session

class UserLogoutHandler:
    @staticmethod
    def get():
        session.clear()  # Clear all session data
        return redirect('/login')
