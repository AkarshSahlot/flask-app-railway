from typing import Union, Optional
import os
from dotenv import load_dotenv
from cloud.storage import putItem, getItem, existsItem, deleteItem  # Existing S3 functions
from .cloud.storage.firebase_service import FirebaseService
import json

load_dotenv()

class StorageService:
    def __init__(self):
        self.use_firebase = os.getenv('USE_FIREBASE', 'false').lower() == 'true'
        self.firebase = FirebaseService() if self.use_firebase else None
    
    def put_item(self, path: str, filedata: Union[str, bytes], content_type: str = 'application/json') -> bool:
        if self.use_firebase:
            return self.firebase.put_item(path, filedata, content_type)
        else:
            # Convert path from stringified JSON list to S3 key format
            if isinstance(path, list):
                path = self._path_to_key(path)
            return putItem(path, filedata)
    
    def get_item(self, path: str) -> Optional[Union[str, bytes]]:
        if self.use_firebase:
            return self.firebase.get_item(path)
        else:
            if isinstance(path, list):
                path = self._path_to_key(path)
            result = getItem(path)
            return result.encode('utf-8') if isinstance(result, str) else result
    
    def exists_item(self, path: str) -> bool:
        if self.use_firebase:
            return self.firebase.exists_item(path)
        else:
            if isinstance(path, list):
                path = self._path_to_key(path)
            return existsItem(path)
    
    def delete_item(self, path: str) -> bool:
        if self.use_firebase:
            return self.firebase.delete_item(path)
        else:
            if isinstance(path, list):
                path = self._path_to_key(path)
            return deleteItem(path)
    
    def _path_to_key(self, path_list: list) -> str:
        """Convert path list to S3 compatible key string"""
        return '/'.join(path_list)
    
    # Directory and file operations to match your existing API
    def create_dir(self, path: list) -> bool:
        dir_data = {
            "data": json.dumps([]),
            "path": path,
            "type": "dir"
        }
        return self.put_item(self._path_to_key(path), json.dumps(dir_data))
    
    def create_file(self, path: list, data: str) -> bool:
        if len(path) <= 1:
            return False
        
        parent_path = path[:-1]
        parent_data = self.get_item(parent_path)
        if parent_data is None:
            return False
        
        file_data = {
            "data": data,
            "path": path,
            "type": "file"
        }
        
        if not self.put_item(self._path_to_key(path), json.dumps(file_data)):
            return False
        
        # Update parent directory listing
        parent_obj = json.loads(parent_data.decode('utf-8'))
        files_list = json.loads(parent_obj["data"])
        files_list.append(path[-1])
        parent_obj["data"] = json.dumps(files_list)
        
        return self.put_item(self._path_to_key(parent_path), json.dumps(parent_obj))
    
    def update_file(self, path: list, data: str) -> bool:
        file_data = self.get_item(path)
        if file_data is None:
            return False
        
        file_obj = json.loads(file_data.decode('utf-8'))
        file_obj["data"] = data
        return self.put_item(self._path_to_key(path), json.dumps(file_obj))
    
    def delete_file(self, path: list) -> bool:
        # First get parent directory
        parent_path = path[:-1]
        parent_data = self.get_item(parent_path)
        if parent_data is None:
            return False
        
        # Update parent directory
        parent_obj = json.loads(parent_data.decode('utf-8'))
        files_list = json.loads(parent_obj["data"])
        files_list.remove(path[-1])
        parent_obj["data"] = json.dumps(files_list)
        
        if not self.put_item(self._path_to_key(parent_path), json.dumps(parent_obj)):
            return False
        
        # Then delete the file
        return self.delete_item(self._path_to_key(path))