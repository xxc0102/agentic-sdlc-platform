import type { OssUploadPolicy, UploadedAsset } from "../types/models";
import { getRuntimeConfig, getSession } from "../utils/storage";
import { createUploadPolicy } from "./api";

export async function uploadImages(options?: {
  files: Array<{ path: string; name: string; size?: number; type?: string }>;
  directory?: string;
  bizType?: string;
}) {
  const results: UploadedAsset[] = [];
  const files = options?.files || [];

  for (const file of files) {
    const policy = await createUploadPolicy({
      fileName: file.name,
      mimeType: file.type,
      directory: options?.directory,
      bizType: options?.bizType,
    });
    const uploaded = await uploadSingleFile(file, policy);
    results.push(uploaded);
  }

  return results;
}

async function uploadSingleFile(
  file: { path: string; name: string; size?: number; type?: string },
  policy: OssUploadPolicy,
): Promise<UploadedAsset> {
  const session = getSession();
  const config = getRuntimeConfig();
  const uploadUrl =
    policy.uploadUrl ||
    (policy as any).host ||
    `${config.apiBaseUrl}/uploads/direct`;
  const method = policy.method || "POST";
  const fileFieldName = policy.fileFieldName || (policy as any).fieldName || "file";
  const formData = normalizeFormData(policy.formData || (policy as any).fields);
  const header = {
    ...(policy.headers || {}),
    ...(session?.accessToken ? { Authorization: `Bearer ${session.accessToken}` } : {}),
  };

  const response =
    method === "PUT"
      ? await uploadByPut(file.path, uploadUrl, header)
      : await new Promise<any>((resolve, reject) => {
          wx.uploadFile({
            url: uploadUrl,
            filePath: file.path,
            name: fileFieldName,
            formData,
            header,
            timeout: 20000,
            success: (result: any) => {
              if (result.statusCode >= 200 && result.statusCode < 300) {
                resolve(safeJsonParse(result.data));
                return;
              }
              reject(new Error(`上传失败 (${result.statusCode || "unknown"})`));
            },
            fail: reject,
          });
        });

  const url =
    policy.publicUrl ||
    policy.fileUrl ||
    response?.url ||
    response?.fileUrl ||
    response?.publicUrl ||
    response?.data?.url ||
    response?.data?.fileUrl;

  if (!url) {
    throw new Error("上传成功但未返回可用文件地址");
  }

  return {
    assetId: (policy as any).assetId || response?.assetId || response?.data?.assetId,
    url,
    objectKey: policy.objectKey || response?.objectKey || response?.data?.objectKey,
    name: file.name,
    size: file.size,
    mimeType: file.type,
  };
}

function normalizeFormData(input?: Record<string, string | number | boolean>) {
  if (!input) {
    return {};
  }
  return Object.keys(input).reduce<Record<string, string>>((acc, key) => {
    acc[key] = String(input[key]);
    return acc;
  }, {});
}

function safeJsonParse(input: any) {
  if (!input || typeof input !== "string") {
    return input;
  }
  try {
    return JSON.parse(input);
  } catch {
    return { raw: input };
  }
}

async function uploadByPut(filePath: string, url: string, header: Record<string, string>) {
  const fileBuffer = await new Promise<ArrayBuffer>((resolve, reject) => {
    wx.getFileSystemManager().readFile({
      filePath,
      success: (result: any) => resolve(result.data),
      fail: reject,
    });
  });

  return new Promise<any>((resolve, reject) => {
    wx.request({
      url,
      method: "PUT",
      data: fileBuffer,
      header,
      success: (result: any) => {
        if (result.statusCode >= 200 && result.statusCode < 300) {
          resolve(safeJsonParse(result.data) || {});
          return;
        }
        reject(new Error(`上传失败 (${result.statusCode || "unknown"})`));
      },
      fail: reject,
    });
  });
}
