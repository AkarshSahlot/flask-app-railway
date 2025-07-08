import firebase_admin
from firebase_admin import credentials, firestore, storage
import os
from dotenv import load_dotenv
import json
from typing import Union, Optional

load_dotenv()

class FirebaseService:
    _initialized = False
    
    @classmethod
    def initialize(cls):
        if not cls._initialized:
            cred_path = os.getenv('FIREBASE_CREDENTIALS_PATH')
            bucket_name = os.getenv('FIREBASE_STORAGE_BUCKET')
            
            if not firebase_admin._apps:
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred, {
                    'storageBucket': bucket_name
                })
            cls._initialized = True
    
    def __init__(self):
        self.initialize()
        self.db = firestore.client()
        self.bucket = storage.bucket()
    
    def put_item(self, path: str, filedata: Union[str, bytes], content_type: str = 'application/json') -> bool:
        try:
            blob = self.bucket.blob(path)
            if isinstance(filedata, str):
                filedata = filedata.encode('utf-8')
            blob.upload_from_string(
                filedata,
                content_type=content_type
            )
            return True
        except Exception as e:
            print(f"Firebase put_item error: {e}")
            return False
    
    def get_item(self, path: str) -> Optional[Union[str, bytes]]:
        try:
            blob = self.bucket.blob(path)
            return blob.download_as_text() if blob.content_type.startswith('text/') else blob.download_as_bytes()
        except Exception as e:
            if hasattr(e, 'code') and e.code == 404:
                return None
            print(f"Firebase get_item error: {e}")
            return None
    
    def exists_item(self, path: str) -> bool:
        try:
            blob = self.bucket.blob(path)
            return blob.exists()
        except Exception as e:
            print(f"Firebase exists_item error: {e}")
            return False
    
    def delete_item(self, path: str) -> bool:
        try:
            blob = self.bucket.blob(path)
            blob.delete()
            return True
        except Exception as e:
            print(f"Firebase delete_item error: {e}")
            return False
    
    def save_metadata(self, collection: str, doc_id: str, data: dict) -> bool:
        try:
            doc_ref = self.db.collection(collection).document(doc_id)
            doc_ref.set(data)
            return True
        except Exception as e:
            print(f"Firebase save_metadata error: {e}")
            return False
    
    def get_metadata(self, collection: str, doc_id: str) -> Optional[dict]:
        try:
            doc_ref = self.db.collection(collection).document(doc_id)
            doc = doc_ref.get()
            return doc.to_dict() if doc.exists else None
        except Exception as e:
            print(f"Firebase get_metadata error: {e}")
            return None