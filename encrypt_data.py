import json
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_OAEP
from data_generator import generate_health_data

def encrypt_data():
    data = generate_health_data()
    data_bytes = json.dumps(data).encode()

    public_key = RSA.import_key(open("patient_public.pem").read())
    cipher = PKCS1_OAEP.new(public_key)
    encrypted_data = cipher.encrypt(data_bytes)

    with open("encrypted_data.bin", "wb") as f:
        f.write(encrypted_data)

    print("Patient data encrypted successfully")

if __name__ == "__main__":
    encrypt_data()
