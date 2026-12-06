import React, { useEffect, useState } from "react";
import RoomListView from "./RoomListView.jsx";

const CONFLICT_MESSAGE =
  "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다.";

// SCR-001 회의실 목록 및 예약. 상태: default / reservation_conflict
export default function App() {
  const [rooms, setRooms] = useState([]);
  const [loadError, setLoadError] = useState("");
  const [roomId, setRoomId] = useState("");
  const [date, setDate] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [screenState, setScreenState] = useState("default");
  const [errorMessage, setErrorMessage] = useState("");
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/rooms")
      .then(async (res) => {
        const data = await res.json().catch(() => null);
        if (!res.ok) throw new Error((data && data.detail) || "");
        return data;
      })
      .then((data) => {
        if (!cancelled) setRooms(data);
      })
      .catch((e) => {
        if (!cancelled) setLoadError(e.message || "회의실 목록을 불러오지 못했습니다.");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const canSubmit = Boolean(roomId && date && startTime && endTime) && !submitting;

  async function handleSubmit(e) {
    e.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setScreenState("default");
    setErrorMessage("");
    setResult(null);
    try {
      const res = await fetch("/api/reservations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          room_id: Number(roomId),
          date,
          start_time: startTime,
          end_time: endTime,
        }),
      });
      const data = await res.json().catch(() => null);
      if (res.status === 409) {
        setScreenState("reservation_conflict");
      } else if (!res.ok) {
        setErrorMessage((data && data.detail) || "예약을 저장하지 못했습니다. 다시 시도해 주세요.");
      } else {
        setResult(data);
      }
    } catch (err) {
      setErrorMessage("예약을 저장하지 못했습니다. 다시 시도해 주세요.");
    } finally {
      setSubmitting(false);
    }
  }

  const resultRoom = result ? rooms.find((r) => r.id === result.room_id) : null;

  return (
    <main className="page" data-screen="SCR-001" data-state={screenState}>
      <h1>회의실 예약</h1>

      {loadError ? (
        <p className="error" role="alert">{loadError}</p>
      ) : (
        <RoomListView rooms={rooms} />
      )}

      <form className="reservation-form" onSubmit={handleSubmit}>
        <label>
          회의실 선택
          <select value={roomId} onChange={(e) => setRoomId(e.target.value)}>
            <option value="">회의실 선택</option>
            {rooms.map((room) => (
              <option key={room.id} value={room.id}>
                {room.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          날짜
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </label>
        <label>
          시작 시각
          <input type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} />
        </label>
        <label>
          끝 시각
          <input type="time" value={endTime} onChange={(e) => setEndTime(e.target.value)} />
        </label>
        <button type="submit" disabled={!canSubmit}>
          예약하기
        </button>
      </form>

      {screenState === "reservation_conflict" && (
        <p className="message conflict" role="alert" data-state="reservation_conflict">
          {CONFLICT_MESSAGE}
        </p>
      )}
      {errorMessage && (
        <p className="message error" role="alert">
          {errorMessage}
        </p>
      )}
      {result && (
        <p className="message result" data-testid="reservation-result">
          {resultRoom ? resultRoom.name : result.room_id} / {result.date} / {result.start_time} ~ {result.end_time}
        </p>
      )}
    </main>
  );
}
