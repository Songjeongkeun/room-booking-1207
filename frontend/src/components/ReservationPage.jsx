import React, { useEffect, useState } from "react";
import RoomListView, { RoomSelect } from "./RoomListView.jsx";
import BookerNameField, { isBookerNameValid } from "./BookerNameField.jsx";
import { createReservation, getRooms } from "../api.js";

// 화면 계획(SCR-001, Figma node 2:304)의 reservation_conflict 문구
const CONFLICT_MESSAGE = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다.";
const SAVE_FAILED_MESSAGE = "예약을 저장하지 못했습니다. 다시 시도해 주세요.";
const ROOMS_FAILED_MESSAGE = "회의실 목록을 불러오지 못했습니다.";

// SCR-001 회의실 목록 및 예약. 상태: default / reservation_conflict
export default function ReservationPage({ onReserved }) {
  const [rooms, setRooms] = useState([]);
  const [loadError, setLoadError] = useState("");
  const [roomId, setRoomId] = useState("");
  const [date, setDate] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [bookerName, setBookerName] = useState("");
  const [screenState, setScreenState] = useState("default");
  const [errorMessage, setErrorMessage] = useState("");
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getRooms().then((res) => {
      if (cancelled) return;
      if (res.ok && Array.isArray(res.data)) setRooms(res.data);
      else setLoadError((res.data && res.data.detail) || ROOMS_FAILED_MESSAGE);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // 회의실, 날짜, 시작 시각, 끝 시각이 모두 선택되고 예약자 이름이 공백 제거 후 비어 있지 않을 때만 활성화
  const canSubmit =
    Boolean(roomId && date && startTime && endTime) && isBookerNameValid(bookerName) && !submitting;

  async function handleSubmit(e) {
    e.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setScreenState("default");
    setErrorMessage("");
    setResult(null);
    const res = await createReservation({
      room_id: Number(roomId),
      date,
      start_time: startTime,
      end_time: endTime,
      booker_name: bookerName.trim(),
    });
    if (res.status === 409) {
      setScreenState("reservation_conflict");
    } else if (!res.ok) {
      setErrorMessage((res.data && res.data.detail) || SAVE_FAILED_MESSAGE);
    } else {
      setResult(res.data);
      if (onReserved) onReserved(res.data);
    }
    setSubmitting(false);
  }

  const resultRoom = result ? rooms.find((r) => r.id === result.room_id) : null;

  return (
    <section className="page" data-screen="SCR-001" data-state={screenState}>
      <h1>회의실 예약</h1>

      {loadError ? (
        <p className="message error" role="alert">
          {loadError}
        </p>
      ) : (
        <RoomListView rooms={rooms} />
      )}

      <form className="reservation-form" onSubmit={handleSubmit}>
        <label>
          회의실 선택
          <RoomSelect rooms={rooms} value={roomId} onChange={setRoomId} />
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
        <BookerNameField value={bookerName} onChange={setBookerName} />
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
    </section>
  );
}
