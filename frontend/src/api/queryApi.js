import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
});

export async function submitQuery({
  question,
  conversationId = null,
}) {
  const response = await api.post(
    "/api/v1/query",
    {
      question,
      conversation_id: conversationId,
    },
    {
      headers: {
        "X-API-Key": import.meta.env.VITE_API_KEY,
      },
    }
  );

  return response.data;
}