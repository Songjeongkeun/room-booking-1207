import React from "react";

// SCR-001 회의실 목록 (Figma node 2:304): 각 회의실마다 '회의실 이름 / 수용 인원'을 반복 표시
export default function RoomListView({ rooms }) {
  return (
    <ul className="room-list" aria-label="회의실 목록">
      {rooms.map((room) => (
        <li key={room.id} className="room-item">
          <span className="room-name">{room.name}</span>
          {" / "}
          <span className="room-capacity">{room.capacity}명</span>
        </li>
      ))}
    </ul>
  );
}

// 같은 목록으로 구성하는 회의실 선택 드롭다운
export function RoomSelect({ rooms, value, onChange }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">회의실 선택</option>
      {rooms.map((room) => (
        <option key={room.id} value={room.id}>
          {room.name}
        </option>
      ))}
    </select>
  );
}
