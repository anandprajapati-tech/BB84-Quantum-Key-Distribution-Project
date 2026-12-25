"""
otp_encryption.py
=================
Optional educational One-Time-Pad (OTP) demonstration.

The sifted key produced by BB84 is used as a one-time pad:

    cipher_bits = message_bits  XOR  key_bits
    message     = cipher_bits   XOR  key_bits        (same key!)

The OTP is only information-theoretically secure when
  * the key is truly random,
  * the key is at least as long as the message,
  * the key is used **once** and never reused.

This is an educational demonstration, not a production cryptosystem.
"""

from __future__ import annotations

from typing import Dict, List

from utils import bits_to_string


def text_to_bits(text: str, width: int = 8) -> List[int]:
    """Convert text into a flat list of bits (``width`` bits per character)."""
    if not text:
        return []
    bits: List[int] = []
    for ch in text:
        code = ord(ch)
        bits.extend(int(b) for b in format(code, f"0{width}b"))
    return bits


def bits_to_text(bits: List[int], width: int = 8) -> str:
    """Inverse of :func:`text_to_bits`."""
    chars = []
    for i in range(0, len(bits) - (len(bits) % width), width):
        chunk = bits[i:i + width]
        value = int("".join(str(int(b)) for b in chunk), 2)
        chars.append(chr(value))
    return "".join(chars)


def xor_bits(a: List[int], b: List[int]) -> List[int]:
    """XOR two equal-length bit lists."""
    if len(a) != len(b):
        raise ValueError("bit lists must have the same length")
    return [int(x) ^ int(y) for x, y in zip(a, b)]


def encrypt(message: str, key_bits: List[int]) -> Dict[str, object]:
    """Encrypt ``message`` with the given OTP key bits.

    Raises
    ------
    ValueError if the key is shorter than the message (never truncate a pad
    silently – OTP requires a key at least as long as the message).
    """
    msg_bits = text_to_bits(message)
    if len(key_bits) < len(msg_bits):
        raise ValueError(
            f"Insufficient key material: need {len(msg_bits)} bits, have {len(key_bits)}"
        )
    used_key = [int(b) for b in key_bits[:len(msg_bits)]]
    cipher = xor_bits(msg_bits, used_key)
    return {
        "message": message,
        "message_bits": msg_bits,
        "used_key": used_key,
        "cipher_bits": cipher,
        "cipher_binary": bits_to_string(cipher),
        "message_binary": bits_to_string(msg_bits),
        "key_binary": bits_to_string(used_key),
    }


def decrypt(cipher_bits: List[int], key_bits: List[int]) -> str:
    """Decrypt cipher bits with the same OTP key."""
    plain = xor_bits(cipher_bits, [int(b) for b in key_bits[:len(cipher_bits)]])
    return bits_to_text(plain)


def onetime_pad_demo(message: str, key_bits: List[int]) -> Dict[str, object]:
    """Full OTP demonstration returning the original/encrypted/decrypted text."""
    enc = encrypt(message, key_bits)
    decrypted = decrypt(enc["cipher_bits"], enc["used_key"])
    enc["decrypted"] = decrypted
    enc["success"] = (decrypted == message)
    enc["key_bits_available"] = len(key_bits)
    enc["key_bits_needed"] = len(enc["message_bits"])
    return enc
