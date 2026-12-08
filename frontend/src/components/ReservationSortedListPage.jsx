import React, { useEffect, useState } from "react";
import ReservationTable from "./ReservationTable.jsx";
import { getReservations } from "../api.js";

const LIST_FAILED_MESSAGE = "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요.";

// SCR-003 예약 목록 날짜·시작 시간 정렬 (Figma node 18:134).
// 서버가 돌려준 순서(날짜 → 시작 시각 오름차순)를 그대로 표시한다. 클라이언트에서 다시 정렬하지 않는다.
export default function ReservationSortedListPage({ refreshKey = 0 }) {
  const [reservations, setReservations] = useState([]);
  const [errorMessage, setErrorMessage] = useState("");

  useEffect(() => {
    let cancelled = false;
    getReservations("").then((res) => {
      if (cancelled) return;
      if (res.ok && Array.isArray(res.data)) {
        setReservations(res.data);
        setErrorMessage("");
      } else {
        setErrorMessage((res.data && res.data.detail) || LIST_FAILED_MESSAGE);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [refreshKey]);

  return (
    <section className="page wide" data-screen="SCR-003" data-state="default">
      <h1>예약 목록</h1>
      {errorMessage && (
        <p className="message error" role="alert">
          {errorMessage}
        </p>
      )}
      <ReservationTable reservations={reservations} />
    </section>
  );
}
