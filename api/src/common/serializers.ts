export function toIdString(value: bigint | number | string | null | undefined): string | undefined {
  if (value === null || value === undefined) {
    return undefined;
  }
  return String(value);
}

export function requiredIdString(value: bigint | number | string): string {
  return String(value);
}

export function fromIdString(value: string): bigint {
  return BigInt(value);
}

export function toIsoString(value: Date | string | null | undefined): string | undefined {
  if (!value) {
    return undefined;
  }
  if (typeof value === "string") {
    return new Date(value).toISOString();
  }
  return value.toISOString();
}

export function assetUrlFromRecord(asset: { bucket?: string | null; objectKey?: string | null } | null | undefined) {
  if (!asset?.objectKey) {
    return undefined;
  }
  const publicBaseUrl = process.env.OSS_PUBLIC_BASE_URL?.replace(/\/$/, "");
  if (publicBaseUrl) {
    return `${publicBaseUrl}/${asset.objectKey}`;
  }
  return `oss://${asset.bucket ?? "default"}/${asset.objectKey}`;
}

export function jsonObject(value: unknown): Record<string, unknown> | undefined {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as Record<string, unknown>;
  }
  return undefined;
}
