import firebase_admin
from firebase_admin import credentials, storage, firestore
import os
from dotenv import load_dotenv

load_dotenv()

class FirebaseService:
    _initialized = False
    
    @classmethod
    def initialize(cls):
        if not cls._initialized:
            cred = credentials.Certificate(os.getenv('FIREBASE_CREDENTIALS_PATH'))
            firebase_admin.initialize_app(cred, {
                'storageBucket': os.getenv('FIREBASE_STORAGE_BUCKET'),
                'projectId': os.getenv('FIREBASE_PROJECT_ID')
            })
            cls._initialized = True
    
    def __init__(self):
        self.initialize()
        self.bucket = storage.bucket()
        self.db = firestore.client()