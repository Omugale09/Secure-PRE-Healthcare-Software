import shutil
import os

def upload_to_cloud():
    source = "encrypted_data.bin"
    destination = "../database/encrypted_data.bin"

    if os.path.exists(source):
        shutil.copy(source, destination)
        print("Encrypted data uploaded to cloud storage")
    else:
        print("Encryption file not found")

if __name__ == "__main__":
    upload_to_cloud()
