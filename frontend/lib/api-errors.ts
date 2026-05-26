type ValidationErrorDetail = {
  msg?: string;
  loc?: Array<string | number>;
};

const formatDetail = (detail: unknown): string | null => {
  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") {
          const validation = item as ValidationErrorDetail;
          const field = validation.loc?.filter((part) => part !== "body").join(".");
          return field && validation.msg ? `${field}: ${validation.msg}` : validation.msg;
        }
        return null;
      })
      .filter(Boolean);

    return messages.length ? messages.join(" ") : null;
  }

  if (detail && typeof detail === "object" && "msg" in detail) {
    return String((detail as ValidationErrorDetail).msg);
  }

  return null;
};

export const getApiErrorMessage = (error: unknown, fallback: string): string => {
  if (error && typeof error === "object" && "response" in error) {
    const response = (error as { response?: { data?: { detail?: unknown } } }).response;
    const message = formatDetail(response?.data?.detail);
    if (message) return message;
  }

  return fallback;
};
