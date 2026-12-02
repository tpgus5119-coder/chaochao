# -*- coding: utf-8 -*-
"""주간시험 6 모의고사 쓰기 3 — 그림(이름표·간판 w3_people.json, 프롬프트 scenes_w3.json) + 모범 5문장 + 앱 채점용 문법 틀(say·facts·pre·post, tools/mock2/w3_accept.py 꼴).
장면: 1 사거리 길 묻기 · 2 주유소 · 3 공원(사람들 기분) · 4 약국 · 5 버스 정류장 (2권 7·8과 주제). 사람 넷씩, 이름표는 그림 왼쪽→오른쪽 차례."""
from common6 import *
_T = ['bây giờ', 'hôm nay']
_MOOD = ['trông', 'có vẻ', 'cảm thấy', 'thấy']
def _m(adjs):
    """기분 말 — 'trông vui · có vẻ vui · cảm thấy vui · rất vui · vui' 를 한꺼번에"""
    out = []
    for a in adjs:
        out += [a, 'rất ' + a, a + ' lắm', a + ' quá'] + [f'{m} {a}' for m in _MOOD] + [f'{m} rất {a}' for m in _MOOD]
    return out
C3_ = {
 1: C3("mock6-1-w3.webp",
       [("Đây là một ngã tư.", "여기는 사거리예요."), ("Chị Kate bị lạc đường.", "케이트 씨는 길을 잃었어요."), ("Anh Long đang chỉ đường cho chị Kate.", "롱 씨는 케이트 씨에게 길을 알려 주고 있어요."),
        ("Ông Sáu đang qua đường.", "사우 할아버지는 길을 건너고 있어요."), ("Anh Phúc đang dừng xe máy ở ngã tư.", "푹 씨는 사거리에서 오토바이를 세우고 있어요.")],
       {'say': ['đây là ngã tư', 'đây là một con đường', 'đây là đường', 'ngã tư có bốn người', 'có bốn người', 'ở ngã tư có bốn người', 'có bốn người ở ngã tư', 'có một tiệm sách', 'ở góc đường có một tiệm sách',
                'tiệm sách ở góc đường', 'tiệm sách nằm ở góc đường', 'đường rất đông', 'đường đông xe', 'đường này đông xe', 'ngã tư rất đông', 'có nhiều xe máy'],
        'facts': [(['chị kate', 'chị ấy', 'cô ấy'], ['bị lạc đường', 'lạc đường', 'đang hỏi đường', 'đang hỏi đường anh long', 'đang hỏi đường người đi đường', 'đang đi lạc', 'đang đứng', 'đang tìm đường', 'đang xem điện thoại', 'là người nước ngoài', 'là khách du lịch'], False),
                  (['anh long', 'anh ấy'], ['đang chỉ đường', 'đang chỉ đường cho chị kate', 'đang chỉ tay', 'đang hướng dẫn chị kate', 'đang giúp chị kate', 'là bảo vệ', 'là người bảo vệ', 'là người đi đường', 'đang đứng', 'rất tốt bụng'], False),
                  (['ông sáu', 'ông ấy', 'cụ già'], ['đang qua đường', 'đang đi qua đường', 'đang băng qua đường', 'đang đi bộ', 'đang đi'], False),
                  (['anh phúc', 'anh ấy'], ['đang dừng xe máy', 'đang dừng xe máy ở ngã tư', 'đang dừng xe', 'đang dừng lại', 'đang ngừng lại', 'đang đi xe máy', 'đang chờ', 'đang ngồi trên xe máy', 'đang đợi ông sáu qua đường', 'đang chờ ông sáu qua đường'], False),
                  (['chị kate và anh long', 'anh long và chị kate'], ['đang nói chuyện', 'đang đứng'], True), (['họ', 'bốn người'], ['đang ở ngã tư', 'đang ở trên đường'], True)],
        'pre': _T + ['ở ngã tư', 'trên đường', 'ở góc đường'], 'post': ['ở ngã tư', 'trên đường', 'ở góc đường'] + _T}),
 2: C3("mock6-2-w3.webp",
       [("Đây là trạm xăng.", "여기는 주유소예요."), ("Anh Văn là nhân viên trạm xăng.", "반 씨는 주유소 직원이에요."), ("Chị Hoa đang mua xăng.", "호아 씨는 기름을 사고 있어요."),
        ("Bé Bin đang uống nước.", "빈은 물을 마시고 있어요."), ("Anh Minh đang đứng chờ.", "민 씨는 서서 기다리고 있어요.")],
       {'say': ['đây là một trạm xăng', 'trạm xăng có bốn người', 'có bốn người', 'ở trạm xăng có bốn người', 'có bốn người ở trạm xăng', 'trạm xăng rất đông', 'trạm xăng đông khách', 'có nhiều xe máy', 'trạm xăng có nhiều xe máy'],
        'facts': [(['anh văn', 'anh ấy'], ['là nhân viên trạm xăng', 'là nhân viên', 'là nhân viên của trạm xăng', 'đang làm việc', 'làm việc ở trạm xăng', 'đang bán xăng', 'đang bán xăng cho chị hoa', 'đang đứng'], False),
                  (['chị hoa', 'chị ấy', 'cô ấy'], ['đang mua xăng', 'đang ngồi trên xe máy', 'đang ngồi', 'đang chờ', 'đi xe máy', 'đang đi xe máy'], False),
                  (['bé bin', 'bé', 'em bé', 'thằng bé', 'cậu bé'], ['đang uống nước', 'đang đứng', 'đang uống', 'khát nước', 'bị khát'], False),
                  (['anh minh', 'anh ấy'], ['đang đứng chờ', 'đang chờ', 'đang đứng', 'đang chờ mua xăng', 'đang xem điện thoại', 'đang đứng bên cạnh xe máy'], False),
                  (['anh minh và chị hoa', 'chị hoa và anh minh'], ['đang mua xăng', 'đi xe máy'], True), (['họ', 'bốn người'], ['đang ở trạm xăng'], True)],
        'pre': _T + ['ở trạm xăng', 'trong trạm xăng'], 'post': ['ở trạm xăng', 'trong trạm xăng'] + _T}),
 3: C3("mock6-3-w3.webp",
       [("Đây là công viên Hòa Bình.", "여기는 호아빈 공원이에요."), ("Chị Mai trông rất vui.", "마이 씨는 아주 즐거워 보여요."), ("Anh Nam có vẻ buồn.", "남 씨는 슬퍼 보여요."),
        ("Bé Na đang khóc.", "나는 울고 있어요."), ("Ông Sáu đang đứng trong công viên.", "사우 할아버지는 공원에 서 있어요.")],
       {'say': ['đây là công viên', 'đây là một công viên', 'công viên có bốn người', 'có bốn người', 'trong công viên có bốn người', 'có bốn người trong công viên', 'công viên rất đẹp', 'công viên này rất đẹp',
                'công viên rất rộng', 'công viên rộng rãi', 'công viên rất mát mẻ', 'công viên có nhiều cây', 'thời tiết rất đẹp', 'hôm nay thời tiết đẹp'],
        'facts': [(['chị mai', 'chị ấy', 'cô ấy'], _m(['vui', 'hạnh phúc', 'thoải mái', 'vui vẻ']) + ['đang đọc sách', 'đang ngồi đọc sách', 'đang ngồi', 'đang ngồi trên ghế', 'đang nghỉ ngơi', 'đang cười'], False),
                  (['anh nam', 'anh ấy'], _m(['buồn', 'mệt', 'cô đơn', 'mệt mỏi', 'không vui', 'không khỏe', 'căng thẳng']) + ['đang ngồi', 'đang ngồi một mình', 'đang ngồi trên ghế', 'ngồi một mình'], False),
                  (['bé na', 'bé', 'em bé', 'con bé', 'cô bé'], _m(['buồn']) + ['đang khóc', 'khóc', 'đang đứng khóc', 'đang đứng'], False),
                  (['ông sáu', 'ông ấy', 'cụ già'], _m(['khỏe', 'vui', 'vui vẻ']) + ['đang đứng', 'đang đứng trong công viên', 'đang đứng ở công viên'], False),
                  (['họ', 'bốn người'], ['đang ở công viên', 'đang ở trong công viên'], True)],
        'pre': _T + ['ở công viên', 'trong công viên', 'ở công viên hòa bình'], 'post': ['ở công viên', 'trong công viên', 'ở công viên hòa bình'] + _T}),
 4: C3("mock6-4-w3.webp",
       [("Đây là nhà thuốc.", "여기는 약국이에요."), ("Chị Lan là nhân viên nhà thuốc.", "란 씨는 약국 직원이에요."), ("Anh Đông bị đau đầu.", "동 씨는 머리가 아파요."),
        ("Chị Thư bị ho.", "투 씨는 기침을 해요."), ("Anh James đang ngồi đọc báo.", "제임스 씨는 앉아서 신문을 읽고 있어요.")],
       {'say': ['đây là một nhà thuốc', 'đây là hiệu thuốc', 'đây là một hiệu thuốc', 'nhà thuốc có bốn người', 'có bốn người', 'trong nhà thuốc có bốn người', 'có bốn người trong nhà thuốc', 'nhà thuốc có nhiều thuốc', 'có nhiều thuốc'],
        'facts': [(['chị lan', 'chị ấy', 'cô ấy'], ['là nhân viên nhà thuốc', 'là nhân viên', 'là nhân viên hiệu thuốc', 'đang bán thuốc', 'đang bán thuốc cho anh đông', 'bán thuốc', 'đang làm việc', 'làm việc ở nhà thuốc', 'đang đứng', 'đang đưa thuốc cho anh đông'], False),
                  (['anh đông', 'anh ấy'], ['bị đau đầu', 'đau đầu', 'bị bệnh', 'không khỏe', 'cảm thấy không khỏe', 'trông không khỏe', 'có vẻ không khỏe', 'bị mệt', 'mệt', 'đang mua thuốc', 'mua thuốc', 'đang đứng', 'tự mua thuốc'], False),
                  (['chị thư', 'chị ấy', 'cô ấy'], ['bị ho', 'ho', 'đang ho', 'bị bệnh', 'bị cảm', 'không khỏe', 'cảm thấy không khỏe', 'trông không khỏe', 'có vẻ không khỏe', 'đang chờ', 'đang đứng chờ', 'đang đứng', 'đang chờ mua thuốc'], False),
                  (['anh james', 'anh ấy'], ['đang ngồi đọc báo', 'đang đọc báo', 'đang ngồi', 'đang chờ', 'đang ngồi chờ', 'đang ngồi trên ghế'], False),
                  (['anh đông và chị thư', 'chị thư và anh đông'], ['bị bệnh', 'không khỏe', 'đang mua thuốc'], True), (['họ', 'bốn người'], ['đang ở nhà thuốc', 'đang ở hiệu thuốc'], True)],
        'pre': _T + ['ở nhà thuốc', 'trong nhà thuốc', 'ở hiệu thuốc'], 'post': ['ở nhà thuốc', 'trong nhà thuốc', 'ở hiệu thuốc'] + _T}),
 5: C3("mock6-5-w3.webp",
       [("Đây là trạm xe buýt.", "여기는 버스 정류장이에요."), ("Anh Hùng đang đi đến xe buýt.", "훙 씨는 버스 쪽으로 걸어가고 있어요."), ("Chị Linh đang chờ xe buýt.", "린 씨는 버스를 기다리고 있어요."),
        ("Anh Tom đang nhìn đồng hồ.", "톰 씨는 시계를 보고 있어요."), ("Chị Kim trông rất buồn ngủ.", "김 씨는 아주 졸려 보여요.")],
       {'say': ['đây là một trạm xe buýt', 'đây là bến xe buýt', 'đây là một bến xe buýt', 'đây là bến xe', 'trạm xe buýt có bốn người', 'có bốn người', 'ở trạm xe buýt có bốn người', 'có bốn người ở trạm xe buýt',
                'có một chiếc xe buýt', 'xe buýt đang đi', 'xe buýt đang chạy', 'xe buýt đang đến', 'có xe buýt'],
        'facts': [(['anh hùng', 'anh ấy'], ['đang đi đến xe buýt', 'đang đi ra xe buýt', 'đang đi', 'đang đi bộ', 'đang đi lên xe buýt', 'sắp lên xe buýt', 'đang xách túi'], False),
                  (['chị linh', 'chị ấy', 'cô ấy'], ['đang chờ xe buýt', 'đang đợi xe buýt', 'đang chờ', 'đang đứng chờ', 'đang đứng', 'đang đứng chờ xe buýt'], False),
                  (['anh tom', 'anh ấy'], ['đang nhìn đồng hồ', 'đang xem đồng hồ', 'đang xem giờ', 'đang ngồi', 'đang ngồi trên ghế', 'đang chờ', 'đang chờ xe buýt', 'đang ngồi chờ'] + _m(['lo', 'chán']), False),
                  (['chị kim', 'chị ấy', 'cô ấy'], _m(['buồn ngủ', 'mệt', 'mệt mỏi']) + ['đang ngồi', 'đang ngồi trên ghế', 'đang chờ', 'đang chờ xe buýt', 'đang ngồi chờ'], False),
                  (['chị linh và anh tom', 'anh tom và chị linh', 'anh tom và chị kim', 'chị kim và anh tom', 'chị linh và chị kim', 'chị kim và chị linh'], ['đang chờ xe buýt', 'đang chờ', 'đang đợi xe buýt'], True),
                  (['ba người'], ['đang chờ xe buýt', 'đang đợi xe buýt'], True), (['họ', 'bốn người'], ['đang ở trạm xe buýt', 'đang ở bến xe buýt'], True)],
        'pre': _T + ['ở trạm xe buýt', 'ở bến xe buýt', 'ở bến xe'], 'post': ['ở trạm xe buýt', 'ở bến xe buýt', 'ở bến xe'] + _T}),
}
