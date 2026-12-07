import React, { useEffect, useState } from "react";
import { getReservations } from "../api.js";

const LIST_FAILED_MESSAGE = "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요.";
const NO_RESULTS_MESSAGE = "검색 결과가 없습니다.";

// SCR-002 예약 목록 검색. 상태: default / no_results
export default function ReservationSearchPage() {
  const [query, setQuery] = useState("");
  const [reservations, setReservations] = useState([]);
  const [screenState, setScreenState] = useState("default");
  const [errorMessage, setErrorMessage] = useState("");

  async function search(name) {
    const res = await getReservations(name);
    if (res.ok && Array.isArray(res.data)) {
      setReservations(res.data);
      setErrorMessage("");
      setScreenState(res.data.length === 0 ? "no_results" : "default");
    } else {
      // 실패 시 직전 목록과 상태를 유지하고 안내만 표시
      setErrorMessage((res.data && res.data.detail) || LIST_FAILED_MESSAGE);
    }
  }

  useEffect(() => {
    search("");
  }, []);

  function handleSubmit(e) {
    e.preventDefault();
    // 검색어가 비어 있으면 서버가 전체 목록을 돌려준다.
    search(query);
  }

  return (
    <section className="page wide" data-screen="SCR-002" data-state={screenState}>
      <h1>예약 목록</h1>

      <form className="search-form" onSubmit={handleSubmit}>
        <input
          type="text"
          aria-label="예약자 이름 검색"
          placeholder="예약자 이름 검색"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button type="submit">검색</button>
      </form>

      {errorMessage && (
        <p className="message error" role="alert">
          {errorMessage}
        </p>
      )}

      {screenState === "no_results" ? (
        <p className="message no-results" data-state="no_results">
          {NO_RESULTS_MESSAGE}
        </p>
      ) : (
        <ul className="reservation-list" aria-label="예약 목록">
          {reservations.map((r) => (
            <li key={r.id} className="reservation-item">
              <span className="reservation-room">{r.room_name}</span>
              {" / "}
              <span className="reservation-when">
                {r.date} {r.start_time} ~ {r.end_time}
              </span>
              {r.booker_name ? (
                <>
                  {" / "}
                  <span className="reservation-booker">{r.booker_name}</span>
                </>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
