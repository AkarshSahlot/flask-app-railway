import os
import json

backend = os.getenv("STORAGE_BACKEND", "firebase").lower()

if backend == "firebase":
    import firebase_admin
    from firebase_admin import credentials, storage as fb_storage, db

    firebase_app = None

    def get_bucket():
        global firebase_app
        if not firebase_admin._apps:
            cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            bucket_name = os.getenv("FIREBASE_STORAGE_BUCKET")
            db_url = os.getenv("FIREBASE_DATABASE_URL")
            if not cred_path or not bucket_name or not db_url:
                raise Exception("Missing Firebase config")
            cred = credentials.Certificate(cred_path)
            firebase_app = firebase_admin.initialize_app(cred, {
                'storageBucket': bucket_name,
                'databaseURL': db_url
            })
        else:
            firebase_app = firebase_admin.get_app()
        return fb_storage.bucket()

    def putItem(path, filedata):
        try:
            blob = get_bucket().blob(path)
            blob.upload_from_string(filedata)
            return True
        except Exception as e:
            print(f"Error uploading to Firebase: {e}")
            return False

    def getItem(path):
        try:
            blob = get_bucket().blob(path)
            if not blob.exists():
                return None
            return blob.download_as_text()
        except Exception as e:
            print(f"Error getting item from Firebase: {e}")
            return None

    def existsItem(path):
        try:
            blob = get_bucket().blob(path)
            return blob.exists()
        except Exception as e:
            print(f"Error checking existence in Firebase: {e}")
            return False

    def deleteItem(path):
        try:
            blob = get_bucket().blob(path)
            blob.delete()
            return True
        except Exception as e:
            print(f"Error deleting in Firebase: {e}")
            return False

    def createDir(path):
        try:
            print(f"ℹ️ Firebase doesn't use folders like S3. Creating fake dir: {path}")
            dir_path = "/".join(path)
            filedata = {
                "type": "dir",
                "data": json.dumps([])  # Empty file list
            }
            return putItem(dir_path, json.dumps(filedata))
        except Exception as e:
            print(f"Error creating dir in Firebase: {e}")
            return False

    def createFile(path, data):
        try:
            file_path = "/".join(path)
            putItem(file_path, json.dumps({
                "type": "file",
                "data": data
            }))

            # Update parent directory
            dir_path = "/".join(path[:-1])
            filename = path[-1]
            dir_data = getItem(dir_path)
            if dir_data:
                dir_json = json.loads(dir_data)
                if dir_json.get("type") == "dir":
                    current_files = json.loads(dir_json["data"])
                    if filename not in current_files:
                        current_files.append(filename)
                        dir_json["data"] = json.dumps(current_files)
                        putItem(dir_path, json.dumps(dir_json))
            return True
        except Exception as e:
            print(f"Error creating file in Firebase: {e}")
            return False

    def updateFile(path, data):
        return createFile(path, data)

    def getFile(path):
        try:
            data = getItem("/".join(path))
            if not data:
                return None
            data_json = json.loads(data)
            if data_json.get("type") == "dir":
                return Directory(path[-1], json.loads(data_json["data"]))
            elif data_json.get("type") == "file":
                return File(path[-1], data_json["data"])
            return None
        except Exception as e:
            print(f"Error in getFile: {e}")
            return None

    class File:
        def __init__(self, name, data):
            self.fname = name
            self.data = data

    class Directory:
        def __init__(self, name, filelist):
            self.fname = name
            self.files = [File(i, "") for i in filelist]

    # Aliases for compatibility
    deleteFile = deleteItem
    getFile = getFile
    createFile = createFile
    updateFile = updateFile
    createDir = createDir

else:
    import boto3
    from botocore.exceptions import ClientError

    s3_client = boto3.client(
        's3',
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
    )
    s3_resource = boto3.resource(
        's3',
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
    )
    AspiringStorageBucket = os.getenv("S3_BUCKET_NAME")

    def putItem(path, filedata, bucket_name=None):
        if bucket_name is None:
            bucket_name = AspiringStorageBucket
        try:
            s3_client.put_object(
                Bucket=bucket_name,
                Key=path,
                Body=filedata
            )
            return True
        except ClientError as e:
            print(f"Error putting item: {e}")
            return False

    def getItem(path, bucket_name=None):
        if bucket_name is None:
            bucket_name = AspiringStorageBucket
        try:
            response = s3_client.get_object(
                Bucket=bucket_name,
                Key=path
            )
            return response['Body'].read().decode('utf-8')
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                return None
            print(f"Error getting item: {e}")
            return None

    def existsItem(path, bucket_name=None):
        if bucket_name is None:
            bucket_name = AspiringStorageBucket
        try:
            s3_client.head_object(
                Bucket=bucket_name,
                Key=path
            )
            return True
        except ClientError as e:
            if e.response['Error']['Code'] in ['NoSuchKey', '404']:
                return False
            print(f"Error checking item existence: {e}")
            return False

    def deleteItem(path, bucket_name=None):
        if bucket_name is None:
            bucket_name = AspiringStorageBucket
        try:
            s3_client.delete_object(
                Bucket=bucket_name,
                Key=path
            )
            return True
        except ClientError as e:
            print(f"Error deleting item: {e}")
            return False

print(f"📦 Using unified storage backend: {backend}")
