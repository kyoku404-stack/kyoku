import axios, {
  AxiosError,
  type AxiosInstance,
  type AxiosResponse,
  type InternalAxiosRequestConfig,
} from 'axios';
import { makeFunctionReference } from 'convex/server';
import { CONFIG } from '@/constants/config';
import { convexHttpClient, isConvexConfigured } from '@/services/convexClient';
import { resolveMockApiResponse } from '@/services/mockDemoData';
import {
  ErrorCode,
  type ApiErrorResponse,
  type ApiResponse,
} from '@/types/api';

/**
 * Custom typed error class representing an API error from the backend.
 * Encapsulates the standardized ApiErrorResponse envelope.
 */
export class ApiError extends Error {
  public readonly code: ErrorCode | string;
  public readonly status?: number;
  public readonly details?: unknown;

  constructor(
    message: string,
    code: ErrorCode | string = ErrorCode.INTERNAL_SERVER_ERROR,
    status?: number,
    details?: unknown
  ) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;

    // Restore prototype chain for instanceof checks
    Object.setPrototypeOf(this, ApiError.prototype);
  }
}

/**
 * Standardized Axios HTTP client for KEEP Enterprise Platform.
 * Configured with base URL, authentication interceptor, and structured error handling.
 */
export const apiClient: AxiosInstance = axios.create({
  baseURL: CONFIG.API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
  ...(import.meta.env.MODE !== 'test' && import.meta.env.VITE_LIVE_API !== 'true'
    ? {
        adapter: async (config) => {
          let parsedBody: unknown = config.data;
          if (typeof config.data === 'string') {
            try {
              parsedBody = JSON.parse(config.data);
            } catch {
              parsedBody = config.data;
            }
          }
          const method = (config.method ?? 'GET').toUpperCase();
          const rawUrl = config.url ?? '/';
          const path = rawUrl.split('?')[0].replace(/^\/api\/v1/, '') || '/';
          const params = config.params as Record<string, unknown> | undefined;

          if (isConvexConfigured && convexHttpClient) {
            try {
              const q = <T = unknown>(name: string, args: Record<string, unknown> = {}) =>
                convexHttpClient!.query(makeFunctionReference<'query', Record<string, unknown>, T>(name), args);
              const mut = <T = unknown>(name: string, args: Record<string, unknown> = {}) =>
                convexHttpClient!.mutation(makeFunctionReference<'mutation', Record<string, unknown>, T>(name), args);

              let convexData: unknown = undefined;
              if (path === '/organizations/current' && method === 'GET') {
                convexData = { success: true, data: await q('workspace:getCurrentOrganization'), message: 'OK' };
              } else if (path === '/departments' && method === 'GET') {
                convexData = { success: true, data: await q('workspace:listDepartments'), message: 'OK' };
              } else if (path === '/teams' && method === 'GET') {
                const items = await q<unknown[]>('workspace:listTeams', {
                  departmentId: params?.department_id ? String(params.department_id) : undefined,
                });
                convexData = { success: true, data: { items, total: items.length }, message: 'OK' };
              } else if (path === '/members' && method === 'GET') {
                const items = await q<unknown[]>('workspace:listMembers', {
                  departmentId: params?.department_id ? String(params.department_id) : undefined,
                  teamId: params?.team_id ? String(params.team_id) : undefined,
                  role: params?.role ? String(params.role) : undefined,
                  search: params?.search ? String(params.search) : undefined,
                });
                convexData = {
                  success: true,
                  data: { items, total: items.length, page: 1, page_size: 20, total_pages: 1 },
                  message: 'OK',
                };
              } else if (path === '/projects' && method === 'GET') {
                const items = await q<unknown[]>('workspace:listProjects', {
                  status: params?.status ? String(params.status) : undefined,
                  priority: params?.priority ? String(params.priority) : undefined,
                  teamId: params?.team_id ? String(params.team_id) : undefined,
                  search: params?.search ? String(params.search) : undefined,
                });
                convexData = {
                  success: true,
                  data: { items, total: items.length, page: 1, page_size: 20, total_pages: 1 },
                  message: 'OK',
                };
              } else if (path === '/documents' && method === 'GET') {
                const items = await q<unknown[]>('workspace:listDocuments', {
                  category: params?.category ? String(params.category) : undefined,
                  status: params?.status ? String(params.status) : undefined,
                  projectId: params?.project_id ? String(params.project_id) : undefined,
                  search: params?.search ? String(params.search) : undefined,
                });
                convexData = {
                  success: true,
                  data: { items, total: items.length, page: 1, page_size: 20, total_pages: 1 },
                  message: 'OK',
                };
              } else if (path === '/notifications' && method === 'GET') {
                const items = await q<unknown[]>('workspace:listNotifications', {
                  unreadOnly: Boolean(params?.unread_only),
                });
                convexData = {
                  success: true,
                  data: { items, total: items.length, page: 1, page_size: 20, total_pages: 1 },
                  message: 'OK',
                };
              } else if (path.startsWith('/notifications/') && path.endsWith('/read') && method === 'PATCH') {
                const externalId = path.split('/')[2] ?? '';
                convexData = { success: true, data: await mut('workspace:markNotificationRead', { externalId }), message: 'OK' };
              } else if (path.endsWith('/read-all') && method === 'POST') {
                convexData = { success: true, data: await mut('workspace:markAllNotificationsRead'), message: 'OK' };
              }

              if (convexData !== undefined) {
                return { data: convexData, status: 200, statusText: 'OK', headers: {}, config } as AxiosResponse;
              }
            } catch {
              // Fall back to mock demo data if Convex deployment is not yet pushed/seeded
            }
          }

          const mockPayload = resolveMockApiResponse(
            method,
            rawUrl,
            parsedBody,
            params,
          );
          return {
            data: mockPayload,
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
          } as AxiosResponse;
        },
      }
    : {}),
});

// Request Interceptor: Inject JWT token, normalize paths & request tracing headers
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    // Prevent double /api/v1 prefixing when baseURL already ends with /api/v1
    if (
      config.baseURL?.replace(/\/+$/, '').endsWith('/api/v1') &&
      config.url?.startsWith('/api/v1/')
    ) {
      config.url = config.url.slice('/api/v1'.length);
    }

    const token = localStorage.getItem('keep_auth_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // Attach request tracing ID if not already supplied
    if (config.headers && !config.headers['X-Request-ID']) {
      config.headers['X-Request-ID'] = `req_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
    }

    return config;
  },
  (error: unknown) => Promise.reject(error)
);

// Response Interceptor: Standardize API error payloads to typed ApiError
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorResponse | { detail?: string }>) => {
    const status = error.response?.status;

    if (status === 401) {
      // Clear expired credentials
      localStorage.removeItem('keep_auth_token');
    }

    const responseData = error.response?.data;

    let code: ErrorCode | string = ErrorCode.INTERNAL_SERVER_ERROR;
    let message = error.message || 'An unexpected API error occurred.';
    let details: unknown = null;

    if (responseData) {
      // Check for standardized ApiErrorResponse envelope
      if ('error' in responseData && responseData.error) {
        code = responseData.error.code || ErrorCode.INTERNAL_SERVER_ERROR;
        message = responseData.error.message || message;
        details = responseData.error.details ?? null;
      } else if ('detail' in responseData && typeof responseData.detail === 'string') {
        // Fallback for standard FastAPI detail string
        message = responseData.detail;
        if (status === 404) code = ErrorCode.NOT_FOUND;
        else if (status === 403) code = ErrorCode.AUTH_FORBIDDEN;
        else if (status === 401) code = ErrorCode.AUTH_UNAUTHORIZED;
        else if (status === 422) code = ErrorCode.VALIDATION_ERROR;
      }
    } else if (error.code === 'ECONNABORTED') {
      code = ErrorCode.SERVICE_UNAVAILABLE;
      message = 'Request timeout connecting to backend engine.';
    } else if (!error.response) {
      code = ErrorCode.SERVICE_UNAVAILABLE;
      message = 'Network error: Unable to reach KEEP backend service.';
    }

    return Promise.reject(new ApiError(message, code, status, details));
  }
);

/**
 * Safely unwraps an ApiResponse[T] payload.
 */
export function unwrapData<T>(response: AxiosResponse<ApiResponse<T>>): T {
  return response.data.data;
}

/**
 * Normalizes any caught error into a typed ApiError instance.
 */
export function normalizeApiError(err: unknown): ApiError {
  if (err instanceof ApiError) {
    return err;
  }
  if (err instanceof Error) {
    return new ApiError(err.message, ErrorCode.INTERNAL_SERVER_ERROR);
  }
  return new ApiError('An unknown error occurred.', ErrorCode.INTERNAL_SERVER_ERROR);
}

export default apiClient;
