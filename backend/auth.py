import hashlib
import hmac
import os 

ITTERATIONS = 100000

def hashpin(pin):
    salt = os.urandom(16)
    dd = hashlib.pbkdf2_hmac('sha256', pin.encode(),salt,ITTERATIONS)
    return f'{salt.hex()}${dd.hex()}'

def verify(pin, store):
    salthash, ddhash = store.split('$',1)
    salt = bytes.fromhex(salthash)
    dd = hashlib.pbkdf2_hmac('sha256', pin.encode(),salt,ITTERATIONS)
    return hmac.compare_digest(dd.hex(), ddhash)

#print(verify('sss11', hashpin('sss11') ))