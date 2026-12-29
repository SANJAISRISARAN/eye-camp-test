import { APP_CONFIG } from '../constants/config';

const ALLOWED_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp'];

export function validateFundusImageFile(file) {
  if (!file) return 'Please select a retinal fundus image.';
  const lowerName = file.name.toLowerCase();
  const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
  if (!hasValidExt) {
    return `Unsupported file type. Allowed formats: ${ALLOWED_EXTENSIONS.join(', ')}`;
  }
  const maxBytes = APP_CONFIG.maxUploadSizeMb * 1024 * 1024;
  if (file.size === 0) return 'Selected file is empty.';
  if (file.size > maxBytes) {
    return `File exceeds the maximum allowed size of ${APP_CONFIG.maxUploadSizeMb} MB.`;
  }
  return null;
}

export function extractApiError(error, fallback = 'An unexpected error occurred.') {
  if (!error) return fallback;
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (error.message) return error.message;
  return fallback;
}
