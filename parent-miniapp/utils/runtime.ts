export function withLoading<T>(title: string, task: () => Promise<T>): Promise<T> {
  wx.showLoading({
    title,
    mask: true,
  });
  return task().finally(() => {
    wx.hideLoading();
  });
}

export function showError(error: any, fallback = "操作失败，请稍后重试") {
  const message = extractErrorMessage(error) || fallback;
  wx.showToast({
    title: message,
    icon: "none",
    duration: 2600,
  });
}

export function extractErrorMessage(error: any): string {
  if (!error) {
    return "";
  }
  if (typeof error === "string") {
    return error;
  }
  if (Array.isArray(error.message)) {
    return error.message.join("；");
  }
  if (typeof error.message === "string") {
    return error.message;
  }
  if (typeof error.errMsg === "string") {
    return error.errMsg;
  }
  return "";
}

export function navigate(path: string, params?: Record<string, string | number | undefined>) {
  const query = buildQuery(params);
  wx.navigateTo({
    url: query ? `${path}?${query}` : path,
  });
}

export function reLaunch(path: string, params?: Record<string, string | number | undefined>) {
  const query = buildQuery(params);
  wx.reLaunch({
    url: query ? `${path}?${query}` : path,
  });
}

export function switchTabLike(path: string) {
  wx.reLaunch({
    url: path,
  });
}

export async function confirm(options: {
  title: string;
  content?: string;
  confirmText?: string;
  cancelText?: string;
}): Promise<boolean> {
  return new Promise((resolve) => {
    wx.showModal({
      title: options.title,
      content: options.content || "",
      confirmText: options.confirmText || "确认",
      cancelText: options.cancelText || "取消",
      success: (result: any) => resolve(Boolean(result.confirm)),
      fail: () => resolve(false),
    });
  });
}

export async function promptText(options: {
  title: string;
  placeholder?: string;
  confirmText?: string;
  initialValue?: string;
}): Promise<string | null> {
  return new Promise((resolve) => {
    wx.showModal({
      title: options.title,
      editable: true,
      placeholderText: options.placeholder || "",
      confirmText: options.confirmText || "确认",
      content: options.initialValue || "",
      success: (result: any) => {
        if (!result.confirm) {
          resolve(null);
          return;
        }
        resolve((result.content || "").trim());
      },
      fail: () => resolve(null),
    });
  });
}

export async function chooseAction(itemList: string[]): Promise<number> {
  return new Promise((resolve, reject) => {
    wx.showActionSheet({
      itemList,
      success: (result: any) => resolve(Number(result.tapIndex)),
      fail: (error: any) => {
        if (error?.errMsg?.includes("cancel")) {
          resolve(-1);
          return;
        }
        reject(error);
      },
    });
  });
}

export async function chooseImages(options?: {
  count?: number;
  sizeType?: string[];
  sourceType?: string[];
}): Promise<Array<{ path: string; size?: number; name: string; type?: string }>> {
  return new Promise((resolve, reject) => {
    wx.chooseImage({
      count: options?.count || 3,
      sizeType: (options?.sizeType as any) || ["compressed"],
      sourceType: (options?.sourceType as any) || ["album", "camera"],
      success: (result: any) => {
        const tempFilePaths = result.tempFilePaths || [];
        const tempFiles = result.tempFiles || [];
        resolve(
          tempFilePaths.map((path: string, index: number) => {
            const source = tempFiles[index] || {};
            return {
              path,
              size: source.size,
              type: source.type || inferMimeType(path),
              name: source.name || path.split("/").pop() || `image_${Date.now()}_${index}.jpg`,
            };
          }),
        );
      },
      fail: (error: any) => {
        if (error?.errMsg?.includes("cancel")) {
          resolve([]);
          return;
        }
        reject(error);
      },
    });
  });
}

export function previewImages(urls: string[], current?: string) {
  if (!urls.length) {
    return;
  }
  wx.previewImage({
    urls,
    current: current || urls[0],
  });
}

function buildQuery(params?: Record<string, string | number | undefined>) {
  if (!params) {
    return "";
  }
  return Object.keys(params)
    .filter((key) => params[key] !== undefined && params[key] !== null && params[key] !== "")
    .map((key) => `${encodeURIComponent(key)}=${encodeURIComponent(String(params[key]))}`)
    .join("&");
}

function inferMimeType(path: string) {
  const lower = String(path || "").toLowerCase();
  if (lower.endsWith(".png")) {
    return "image/png";
  }
  if (lower.endsWith(".webp")) {
    return "image/webp";
  }
  if (lower.endsWith(".gif")) {
    return "image/gif";
  }
  return "image/jpeg";
}
