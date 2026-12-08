import React, { useState } from "react";
import ReservationPage from "./components/ReservationPage.jsx";
import ReservationSearchPage from "./components/ReservationSearchPage.jsx";
import ReservationSortedListPage from "./components/ReservationSortedListPage.jsx";

// 예약 화면(SCR-001)과 예약 목록 화면(SCR-002 검색, SCR-003 정렬 목록)을 한 페이지에서 함께 보여준다.
// 예약이 저장되면 refreshKey를 올려 두 목록이 다시 조회하도록 한다.
export default function App() {
  const [refreshKey, setRefreshKey] = useState(0);

  return (
    <div className="app">
      <ReservationPage onReserved={() => setRefreshKey((k) => k + 1)} />
      <ReservationSearchPage refreshKey={refreshKey} />
      <ReservationSortedListPage refreshKey={refreshKey} />
    </div>
  );
}
