const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

export const api = {
  get: async (endpoint: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`);
      if (!response.ok) {
        throw new Error(`API erro: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error("Erro no fetch:", error);
      throw error;
    }
  },
  
  post: async (endpoint: string, data: any) => {
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });
      if (!response.ok) {
        throw new Error(`API erro: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error("Erro no post:", error);
      throw error;
    }
  }
};
