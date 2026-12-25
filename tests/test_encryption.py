"""Tests for the One-Time-Pad encryption demonstration."""

import pytest

from otp_encryption import (
    text_to_bits,
    bits_to_text,
    xor_bits,
    encrypt,
    decrypt,
    onetime_pad_demo,
)
from alice import generate_random_bits


def test_text_bits_roundtrip():
    text = "QUANTUM"
    bits = text_to_bits(text)
    assert len(bits) == len(text) * 8
    assert bits_to_text(bits) == text


def test_xor_bits():
    assert xor_bits([0, 1, 1, 0], [1, 1, 0, 0]) == [1, 0, 1, 0]


def test_xor_length_mismatch():
    with pytest.raises(ValueError):
        xor_bits([0, 1], [0])


def test_encrypt_decrypt_roundtrip():
    message = "BB84"
    key = generate_random_bits(len(message) * 8, seed=11)
    demo = onetime_pad_demo(message, key)
    assert demo["success"] is True
    assert demo["decrypted"] == message
    # ciphertext must differ from the plaintext bits (with overwhelming prob.)
    assert demo["cipher_bits"] != demo["message_bits"]


def test_insufficient_key_raises():
    with pytest.raises(ValueError):
        encrypt("QUANTUM", [0, 1, 0, 1])


def test_key_used_once_never_extended():
    message = "OK"
    key = generate_random_bits(64, seed=1)
    demo = onetime_pad_demo(message, key)
    assert len(demo["used_key"]) == len(message) * 8
