import React, { useState } from "react";
import ReservationPage from "./pages/ReservationPage.jsx";
import ReservationSearchPage from "./pages/ReservationSearchPage.jsx";
import ReservationSortedListPage from "./pages/ReservationSortedListPage.jsx";

// 탭 이름은 화면 계획의 화면 이름(SCR-001/002/003)을 사용한다.
const VIEWS = [
  { id: "reservation", label: "회의실 목록 및 예약", Page: ReservationPage },
  { id: "search", label: "예약 목록 검색", Page: ReservationSearchPage },
  { id: "sorted", label: "예약 목록 날짜·시작 시간 정렬", Page: ReservationSortedListPage },
];

export default function App() {
  const [view, setView] = useState("reservation");
  const current = VIEWS.find((v) => v.id === view) || VIEWS[0];
  const Page = current.Page;

  return (
    <div className="app">
      <nav className="tabs">
        {VIEWS.map((v) => (
          <button
            key={v.id}
            type="button"
            className={view === v.id ? "tab active" : "tab"}
            onClick={() => setView(v.id)}
          >
            {v.label}
          </button>
        ))}
      </nav>
      <Page />
    </div>
  );
}
