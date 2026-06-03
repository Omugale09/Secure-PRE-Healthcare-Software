from Crypto.PublicKey import RSA
import os

if not os.path.exists("doctor_private.pem"):
    key = RSA.generate(2048)

    with open("doctor_private.pem", "wb") as f:
        f.write(key.export_key())

    with open("doctor_public.pem", "wb") as f:
        f.write(key.publickey().export_key())

    print("Doctor keys generated successfully")
else:
    print("Doctor keys already exist")
