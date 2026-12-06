import React from "react";

// 회의실 목록: 각 회의실마다 '회의실 이름 / 수용 인원'을 반복 표시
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
