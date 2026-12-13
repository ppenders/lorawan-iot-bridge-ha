import base64
import struct

def decode(data):
    p=base64.b64decode(data,validate=True)
    if len(p) not in (8,31) or p[:3]!=b'\xb3\x01\x02':
        raise ValueError('Unsupported status')
    return tuple(p[3:8])

def decode_diagnostics(data):
    p=base64.b64decode(data,validate=True)
    if len(p)==31 and p[8]==1:
        return struct.unpack_from("<IIIIIBB",p,9)
    return None

def encode(slot,on,transaction):
    if not 1<=slot<=8 or not 0<=transaction<=255:
        raise ValueError('Invalid command')
    return base64.b64encode(bytes([179,1,1,slot,int(on),transaction])).decode()

def encode_status(transaction):
    return base64.b64encode(bytes([179,1,3,transaction])).decode()
