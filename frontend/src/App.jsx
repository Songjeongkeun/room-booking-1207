import React, { useState } from "react";
import ReservationPage from "./pages/ReservationPage.jsx";
import ReservationSearchPage from "./pages/ReservationSearchPage.jsx";

// 앱 레이아웃과 두 화면(SCR-001 예약, SCR-002 예약 목록 검색) 간 탐색
export default function App() {
  const [view, setView] = useState("reservation");

  return (
    <div className="app">
      <nav className="tabs">
        <button
          type="button"
          className={view === "reservation" ? "tab active" : "tab"}
          onClick={() => setView("reservation")}
        >
          회의실 예약
        </button>
        <button
          type="button"
          className={view === "search" ? "tab active" : "tab"}
          onClick={() => setView("search")}
        >
          예약 목록
        </button>
      </nav>
      {view === "reservation" ? <ReservationPage /> : <ReservationSearchPage />}
    </div>
  );
}
