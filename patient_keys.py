from Crypto.PublicKey import RSA
import os

if not os.path.exists("patient_private.pem"):
    key = RSA.generate(2048)

    with open("patient_private.pem", "wb") as f:
        f.write(key.export_key())

    with open("patient_public.pem", "wb") as f:
        f.write(key.publickey().export_key())

    print("Patient keys generated successfully")
else:
    print("Patient keys already exist")
