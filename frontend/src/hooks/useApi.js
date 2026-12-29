import { useCallback, useState } from 'react';
import { extractApiError } from '../utils/validators';

export function useApi(asyncFn) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const execute = useCallback(
    async (...args) => {
      setLoading(true);
      setError(null);
      try {
        const result = await asyncFn(...args);
        setData(result);
        return { data: result, error: null };
      } catch (err) {
        const message = extractApiError(err);
        setError(message);
        return { data: null, error: message };
      } finally {
        setLoading(false);
      }
    },
    [asyncFn]
  );

  return { data, loading, error, setError, execute };
}
