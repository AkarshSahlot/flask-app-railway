from flask import render_template, request, redirect, session
import logging
from cloud.storage.storage import deleteFile, getFile
import string
import random

def get_random_string(size):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=size))

class UserSheetHandler:
    @staticmethod
    def post():
        if 'user' not in session:
            return redirect('/')
        user = session['user']

        fname = request.form.get("pagename")
        logging.info(request.form)

        path = ["home", user, fname]

        if request.form.get("delete") == "yes":
            logging.info(f"Deleting {fname}")
            deleteFile(path)
            return redirect('/save')

        session_id = get_random_string(6)
        fileobj = getFile(path)

        if fileobj is None:
            logging.info(f"File not found: {fname}")
            return redirect('/save')

        entry = {
            'fname': fname,
            'sheetstr': fileobj.data,
            'sheetmscestr': "",
            'session': session_id
        }

        return render_template("importcollabload.html", entry=entry)
