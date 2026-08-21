import axios from "axios";

const api = axios.create({
  baseURL: "/",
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
    }
  );

  return response.data;
}