from flask import Flask, render_template, request, jsonify
import random
import time

app = Flask(__name__)

# 게임 상태 및 데이터 저장
game_state = {
    'status': 'WAITING', # WAITING, RUNNING, ROUND_END
    'current_round': 1,
    'start_time': 0,
    'duration': 10, # 라운드당 10초로 변경
    'points': [],
    'classes': 2
}
students = {} # {nickname: {'score': 0, 'last_acc': 0, 'finished': False}}

def generate_round_data(round_num):
    pts = []
    if round_num == 1:
        # Round 1: 확실히 분리된 2개 클래스 (난이도: 하)
        game_state['classes'] = 2
        for _ in range(15): pts.append({'x': random.uniform(1.5, 4.5), 'y': random.uniform(5.5, 8.5), 'label': 0})
        for _ in range(15): pts.append({'x': random.uniform(5.5, 8.5), 'y': random.uniform(1.5, 4.5), 'label': 1})
        
    elif round_num == 2:
        # Round 2: 약간 겹치는 2개 클래스 (난이도: 중)
        game_state['classes'] = 2
        for _ in range(25): pts.append({'x': random.uniform(3, 6.5), 'y': random.uniform(4.5, 8), 'label': 0})
        for _ in range(25): pts.append({'x': random.uniform(4.5, 8), 'y': random.uniform(2, 5.5), 'label': 1})
        
    elif round_num == 3:
        # Round 3: 3개 클래스, 약간의 경계 근접 (난이도: 중상)
        game_state['classes'] = 3
        for _ in range(20): pts.append({'x': random.uniform(1, 4.5), 'y': random.uniform(5.5, 9), 'label': 0})
        for _ in range(20): pts.append({'x': random.uniform(5.5, 9), 'y': random.uniform(5.5, 9), 'label': 1})
        for _ in range(20): pts.append({'x': random.uniform(3, 7), 'y': random.uniform(1, 4.5), 'label': 2})
        
    elif round_num == 4:
        # Round 4: 2개 클래스 교차 (XOR 패턴) - 다중 선 필요 (난이도: 상)
        game_state['classes'] = 2
        for _ in range(20): pts.append({'x': random.uniform(1, 4.5), 'y': random.uniform(5.5, 9), 'label': 0})
        for _ in range(20): pts.append({'x': random.uniform(5.5, 9), 'y': random.uniform(1, 4.5), 'label': 0})
        for _ in range(20): pts.append({'x': random.uniform(5.5, 9), 'y': random.uniform(5.5, 9), 'label': 1})
        for _ in range(20): pts.append({'x': random.uniform(1, 4.5), 'y': random.uniform(1, 4.5), 'label': 1})
        
    elif round_num == 5:
        # Round 5: 3개 클래스, 심한 겹침 (난이도: 최상)
        game_state['classes'] = 3
        for _ in range(30): pts.append({'x': random.uniform(2, 7), 'y': random.uniform(5, 9), 'label': 0})
        for _ in range(30): pts.append({'x': random.uniform(5, 9), 'y': random.uniform(3, 8), 'label': 1})
        for _ in range(30): pts.append({'x': random.uniform(2, 6), 'y': random.uniform(1, 6), 'label': 2})
        
    else:
        # Round 6 이상: 무한 루프 난이도 (클래스 랜덤, 퍼짐 정도 증가)
        game_state['classes'] = random.choice([3, 4])
        centers = []
        for i in range(game_state['classes']):
            cx = random.uniform(2.5, 7.5)
            cy = random.uniform(2.5, 7.5)
            centers.append((cx, cy))
            
            data_count = 20 + (round_num * 2) 
            spread = min(4.0, 1.5 + (round_num * 0.2)) 
            
            for _ in range(data_count):
                pts.append({
                    'x': random.uniform(cx - spread, cx + spread),
                    'y': random.uniform(cy - spread, cy + spread),
                    'label': i
                })
    
    # 캔버스 이탈 방지 보정 (모든 값은 0~10 사이의 스케일)
    for p in pts:
        p['x'] = max(0.5, min(9.5, p['x']))
        p['y'] = max(0.5, min(9.5, p['y']))
        
    return pts

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    now = time.time()
    elapsed = now - game_state['start_time']
    remaining = max(0, game_state['duration'] - elapsed) if game_state['status'] == 'RUNNING' else 0
    
    if game_state['status'] == 'RUNNING' and remaining <= 0:
        game_state['status'] = 'ROUND_END'

    ranking_list = [{'name': k, **v} for k, v in students.items() if k != 'teacher']

    return jsonify({
        'state': game_state,
        'remaining': round(remaining, 1),
        'rankings': sorted(ranking_list, key=lambda x: x['score'], reverse=True)
    })

@app.route('/api/join', methods=['POST'])
def join():
    nick = request.json.get('nickname')
    if nick not in students:
        students[nick] = {'score': 0, 'last_acc': 0, 'finished': False}
    return jsonify({'success': True})

@app.route('/api/start', methods=['POST'])
def start_game():
    game_state['status'] = 'RUNNING'
    game_state['points'] = generate_round_data(game_state['current_round'])
    game_state['start_time'] = time.time()
    for nick in students: 
        students[nick]['finished'] = False
    return jsonify({'success': True})

@app.route('/api/submit', methods=['POST'])
def submit():
    data = request.json
    nick = data.get('nickname')
    acc = data.get('accuracy')
    submit_time = data.get('time_left') 

    if game_state['status'] != 'RUNNING' or students[nick]['finished']:
        return jsonify({'success': False})

    round_score = (pow(acc/100, 2) * 800) + (submit_time * 40)
    
    students[nick]['score'] += int(round_score)
    students[nick]['last_acc'] = acc
    students[nick]['finished'] = True
    return jsonify({'success': True, 'added': int(round_score)})

@app.route('/api/next', methods=['POST'])
def next_round():
    game_state['current_round'] += 1
    game_state['status'] = 'WAITING'
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)