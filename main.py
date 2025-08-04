from flask import Flask, g, session
from flask_sqlalchemy import SQLAlchemy
import json
from dotenv import load_dotenv
import os
import requests
from flask import Flask, g, session, request, jsonify
from flask_sqlalchemy import SQLAlchemy
import json
from dotenv import load_dotenv
import os
import requests

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, template_folder='templates')
app.secret_key = os.getenv('SECRET_KEY')

app.config.update(
    MYSQL_HOST=os.getenv('MYSQL_HOST'),
    MYSQL_DATABASE=os.getenv('MYSQL_DATABASE'),
    MYSQL_USER=os.getenv('MYSQL_USER'),
    MYSQL_PASSWORD=os.getenv('MYSQL_PASSWORD'),
    SQLALCHEMY_DATABASE_URI=os.getenv('SQLALCHEMY_DATABASE_URI'),
    SQLALCHEMY_TRACK_MODIFICATIONS=os.getenv('SQLALCHEMY_TRACK_MODIFICATIONS'),
    APP_TITLE=os.getenv('APP_TITLE')
)

# Firebase test routes
@app.route('/test-firebase-login')
def test_firebase_login():
    try:
        from cloud.authenticate.firebase_auth import login_user
        email = "test@example.com"
        password = "testpassword"
        user = login_user(email, password)
        return f"✅ Firebase login successful for: {user['email']}"
    except Exception as e:
        return f"❌ Firebase login failed: {str(e)}"

@app.route('/test-firebase-register')
def test_firebase_register():
    try:
        from cloud.authenticate.firebase_auth import register_user
        email = "test@example.com"
        password = "testpassword"
        user = register_user(email, password)
        return f"✅ Firebase user registered: {user['email']}"
    except Exception as e:
        return f"❌ Firebase registration failed: {str(e)}"

# Initialize SQLAlchemy
db = SQLAlchemy(app)

@app.context_processor
def inject_app_title():
    return dict(APP_TITLE=app.config['APP_TITLE'])

# Base Handler
class BaseHandler:
    @property
    def db(self):
        if 'db' not in g:
            g.db = db
        return g.db

    def get_current_user(self):
        user_json = session.get('user')
        if user_json:
            return json.loads(user_json)
        return None

    def set_current_user(self, user):
        if user:
            session['user'] = json.dumps(user)
        else:
            session.pop('user', None)

@app.before_request
def before_request():
    g.handler = BaseHandler()

@app.teardown_appcontext
def teardown_db(error):
    if 'db' in g:
        g.db.session.close()

# Route Handlers
from route_handlers.Auth.UserLoginHandler import UserLoginHandler
from route_handlers.Auth.UserRegisterHandler import UserRegisterHandler
from route_handlers.Auth.UserLostPasswordHandler import UserLostPasswordHandler
from route_handlers.Auth.UserLogoutHandler import UserLogoutHandler
from route_handlers.Auth.PWResetHandler import PWResetHandler
from route_handlers.SaveHandler import SaveHandler
from route_handlers.HomeHandler import HomeHandler
from route_handlers.UserSheetHandler import UserSheetHandler
from route_handlers.DownloadFileHander import DownloadFileHander
from route_handlers.ImportHandler import ImportHandler
from route_handlers.HTMLToPDFHandler import HtmlToPdfHandler

# Routes
@app.route('/', methods=['GET'])
def index():
    return HomeHandler.get()

@app.route('/login', methods=['GET'])
def login_get():
    return UserLoginHandler.get()

@app.route('/login', methods=['POST'])
def login_post():
    return UserLoginHandler.post()

@app.route('/register', methods=['GET'])
def register_get():
    return UserRegisterHandler.get()

@app.route('/register', methods=['POST'])
def register_post():
    return UserRegisterHandler.post()

@app.route('/lostpw', methods=['GET'])
def lostpw_get():
    return UserLostPasswordHandler.get()

@app.route('/lostpw', methods=['POST'])
def lostpw_post():
    return UserLostPasswordHandler.post()

@app.route('/logout', methods=['GET'])
def logout_get():
    return UserLogoutHandler.get()

@app.route('/logout', methods=['POST'])
def logout_post():
    return UserLogoutHandler.post()

@app.route('/save', methods=['GET'])
def save_get():
    return SaveHandler.get()

@app.route('/save', methods=['POST'])
def save_post():
    return SaveHandler.post()

@app.route('/save-firebase', methods=['POST'])
def save_to_firebase():
    try:
        # 1. Verify authentication
        if 'user' not in session:
            return jsonify({"error": "Authentication required"}), 401

        # 2. Validate request data
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data received"}), 400
            
        filename = data.get('fname')
        sheet_data = data.get('data')
        
        if not filename or not sheet_data:
            return jsonify({"error": "Missing filename or data"}), 400

        # 3. Force Firebase backend
        original_backend = os.getenv("STORAGE_BACKEND")
        os.environ["STORAGE_BACKEND"] = "firebase"
        
        # 4. Dynamic import to ensure correct backend
        from importlib import reload
        from cloud.storage import storage
        reload(storage)
        from cloud.storage.storage import createFile, updateFile, getFile
        
        # 5. Save logic
        path = ["home", session['user'], filename]
        fileobj = getFile(path)
        q
        if fileobj is None:
            createFile(path, sheet_data)
        else:
            updateFile(path, sheet_data)
            
        # 6. Restore original backend
        if original_backend:
            os.environ["STORAGE_BACKEND"] = original_backend
            
        return jsonify({"success": True, "message": f"Saved to Firebase: {filename}"})
        
    except Exception as e:
        import traceback
        traceback.print_exc()  # This will print the full stack trace
        return jsonify({
            "error": "Firebase save failed",
            "details": str(e)
        }), 500

@app.route('/save-aws', methods=['POST'])
def save_aws():
    return jsonify({"data": "AWS storage coming soon!"}), 501  

@app.route('/usersheet', methods=['POST'])
def usersheet_post():
    return UserSheetHandler.post()

@app.route('/pwreset', methods=['GET'])
def pwreset_get():
    return PWResetHandler.get()

@app.route('/pwreset', methods=['POST'])
def pwreset_post():
    return PWResetHandler.post()

@app.route('/downloadfile', methods=['POST'])
def download_post():
    return DownloadFileHander.post()

@app.route('/import', methods=['GET'])
def import_get():
    return ImportHandler.get()

@app.route('/import', methods=['POST'])
def import_post():
    return ImportHandler.post()

@app.route('/htmltopdf', methods=['GET'])
def htmltopdf_get():
    return HtmlToPdfHandler.get()

@app.route('/htmltopdf', methods=['POST'])
def htmltopdf_post():
    return HtmlToPdfHandler.post()
@app.route('/updates', methods=['POST'])
def handle_updates():
    return jsonify({"status": "success", "message": "Updates endpoint working"})

if __name__ == '__main__':
    app.run(debug=True)
