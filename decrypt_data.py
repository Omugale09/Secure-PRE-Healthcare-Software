from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_OAEP

def decrypt_data():
    private_key = RSA.import_key(open("doctor_private.pem").read())
    cipher = PKCS1_OAEP.new(private_key)

    encrypted_data = open("../database/encrypted_data.bin", "rb").read()

    try:
        decrypted = cipher.decrypt(encrypted_data)
        print("Decrypted Patient Data:")
        print(decrypted.decode())
    except:
        print("Decryption failed: PRE authorization required")

if __name__ == "__main__":
    decrypt_data()
