import React from "react";

// 예약 목록(예약자 이름, 회의실, 날짜, 시작 시각, 끝 시각)을 받은 순서 그대로 표시한다.
// 정렬은 서버(ORDER BY date, start_time ...)가 담당하며 여기서는 순서를 바꾸지 않는다.
export default function ReservationTable({ reservations }) {
  return (
    <table className="reservation-table" aria-label="예약 목록">
      <thead>
        <tr>
          <th>예약자 이름</th>
          <th>회의실</th>
          <th>날짜</th>
          <th>시작 시각</th>
          <th>끝 시각</th>
        </tr>
      </thead>
      <tbody>
        {reservations.map((r) => (
          <tr key={r.id} className="reservation-item">
            <td>{r.booker_name || "-"}</td>
            <td>{r.room_name}</td>
            <td>{r.date}</td>
            <td>{r.start_time}</td>
            <td>{r.end_time}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
