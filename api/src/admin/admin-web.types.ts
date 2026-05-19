export interface AdminWebPaginationQuery {
  current?: number;
  size?: number;
  keyword?: string;
  status?: string;
  category?: string;
  seasonId?: string;
  classId?: string;
  teacherId?: string;
  studentId?: string;
  parentId?: string;
  startDate?: string;
  endDate?: string;
  [key: string]: string | number | boolean | undefined;
}

export interface AdminWebListResponse<T = Record<string, unknown>> {
  records: T[];
  current: number;
  size: number;
  total: number;
}

export interface AdminWebOverviewResponse extends Record<string, string | number | boolean | null | undefined> {}

export interface AdminWebDetailResponse extends Record<string, unknown> {
  id: string | number;
}

export interface AdminWebActionPayload {
  id?: string | number;
  ids?: Array<string | number>;
  remark?: string;
  status?: string;
  [key: string]: unknown;
}
