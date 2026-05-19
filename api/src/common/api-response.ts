export interface ApiEnvelope<T> {
  code: number;
  msg: string;
  data: T;
}

export function ok<T>(data: T, msg = "ok"): ApiEnvelope<T> {
  return {
    code: 200,
    msg,
    data,
  };
}
