import argon2 from "argon2";
import { timingSafeEqual } from "node:crypto";

function safeStringBuffer(value: string) {
  return Buffer.from(value.normalize("NFKC"));
}

export async function verifyPassword(password: string, storedHash: string | null | undefined) {
  if (!storedHash) {
    return false;
  }

  if (storedHash.startsWith("$argon2")) {
    try {
      return await argon2.verify(storedHash, password);
    } catch {
      return false;
    }
  }

  if (storedHash.startsWith("plain:")) {
    const plainPassword = storedHash.slice("plain:".length);
    const left = safeStringBuffer(password);
    const right = safeStringBuffer(plainPassword);
    return left.length === right.length && timingSafeEqual(left, right);
  }

  return false;
}
