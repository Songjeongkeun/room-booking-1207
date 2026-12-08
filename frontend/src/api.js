// /api 호출 헬퍼: 항상 { ok, status, data } 를 돌려주고, 네트워크 오류는 status 0 으로 돌려준다.
export async function request(path, options) {
  try {
    const res = await fetch(path, options);
    const data = await res.json().catch(() => null);
    return { ok: res.ok, status: res.status, data };
  } catch (err) {
    return { ok: false, status: 0, data: null };
  }
}

export function getRooms() {
  return request("/api/rooms");
}

export function createReservation(payload) {
  return request("/api/reservations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getReservations(bookerName) {
  const name = (bookerName || "").trim();
  const query = name ? `?booker_name=${encodeURIComponent(name)}` : "";
  return request(`/api/reservations${query}`);
}
