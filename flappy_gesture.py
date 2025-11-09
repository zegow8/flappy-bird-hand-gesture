# python flappy_gesture.py

import cv2
import pygame
import random
import sys
import numpy as np
from pygame.locals import *
from cvzone.HandTrackingModule import HandDetector

# Initialize pygame
pygame.init()

# Game settings
WIDTH, HEIGHT = 800, 600
FPS = 60
FONT = pygame.font.Font(None, 74)
FONT_SMALL = pygame.font.Font(None, 36)
FONT_INPUT = pygame.font.Font(None, 48)

# Warna tema abu-abu/hutan hitam putih
BACKGROUND_COLOR = (30, 30, 30)
PRIMARY_COLOR = (100, 100, 100)
SECONDARY_COLOR = (60, 60, 60)
ACCENT_COLOR = (200, 200, 200)
TEXT_COLOR = (240, 240, 240)
WARNING_COLOR = (255, 100, 100)
BALL_COLOR = (220, 220, 220)

# Warna obstacle
OBSTACLE_COLORS = [
    (80, 80, 80),
    (100, 100, 100),
    (120, 120, 120),
    (90, 90, 90),
    (110, 110, 110)
]

# Initialize camera dengan error handling
try:
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 60)
    camera_available = True
    print("Camera initialized successfully")
except:
    camera_available = False
    print("Camera not available, using keyboard controls")

# Hand detector
try:
    detector = HandDetector(detectionCon=0.7, maxHands=1)
    hand_detector_available = True
    print("Hand detector initialized successfully")
except:
    hand_detector_available = False
    print("Hand detector not available, using keyboard controls")

# Pygame screen
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Flappy Gesture Game")
clock = pygame.time.Clock()

# Load background image
try:
    bg_image = pygame.image.load("anjay.jpg")
    bg_image = pygame.transform.scale(bg_image, (WIDTH, HEIGHT))
    print("Background image loaded successfully")
except:
    bg_image = pygame.Surface((WIDTH, HEIGHT))
    bg_image.fill(BACKGROUND_COLOR)
    print("Using default background")

# Load and play music
try:
    pygame.mixer.music.load("mangea.mp3")
    pygame.mixer.music.play(-1)
    pygame.mixer.music.set_volume(0.7)
    print("Music loaded successfully")
except Exception as e:
    print(f"Music error: {e}")

# Ball settings
ball_radius = 20
ball_x = 150
ball_y = HEIGHT // 2
ball_speed = 0
gravity = 0.7
jump_strength = -12

# Obstacle settings
game_speed = 5
obstacles = []
OBSTACLE_WIDTH = 70
OBSTACLE_GAP = 250
OBSTACLE_FREQUENCY = 1600  # Lebih cepat
last_obstacle_time = 0
MIN_SPACING = 180  # JAUH LEBIH DEKAT

# Game variables
score = 0
game_over = False
player_name = ""
last_hand_time = 0
hand_not_detected = False

# Tipe-tipe rintangan dengan difficulty progression
OBSTACLE_TYPES = {
    'normal': {'gap': 250, 'width': 70, 'speed_mult': 1.0, 'weight': 5},
    'narrow': {'gap': 200, 'width': 65, 'speed_mult': 1.2, 'weight': 3},
    'wide': {'gap': 280, 'width': 90, 'speed_mult': 0.9, 'weight': 4},
    'moving': {'gap': 230, 'width': 70, 'speed_mult': 1.1, 'weight': 4},  # Increased weight
    'double': {'gap': 220, 'width': 75, 'speed_mult': 1.3, 'weight': 2},
    'zigzag': {'gap': 240, 'width': 70, 'speed_mult': 1.15, 'weight': 3},  # Increased weight
    'gap_change': {'gap': 260, 'width': 80, 'speed_mult': 1.05, 'weight': 2}
}

def get_obstacle_weights(score):
    """Return weights berdasarkan score untuk obstacle variety"""
    if score < 3:
        # Early game: mostly normal, some wide
        return {'normal': 6, 'narrow': 2, 'wide': 4, 'moving': 3, 'double': 1, 'zigzag': 2, 'gap_change': 2}
    elif score < 8:
        # Medium: introduce narrow and moving
        return {'normal': 4, 'narrow': 4, 'wide': 3, 'moving': 5, 'double': 2, 'zigzag': 3, 'gap_change': 3}
    elif score < 15:
        # Hard: more variety
        return {'normal': 2, 'narrow': 5, 'wide': 2, 'moving': 6, 'double': 3, 'zigzag': 4, 'gap_change': 4}
    elif score < 25:
        # Expert: challenging obstacles
        return {'normal': 1, 'narrow': 5, 'wide': 1, 'moving': 7, 'double': 4, 'zigzag': 5, 'gap_change': 5}
    else:
        # Master: mostly difficult obstacles
        return {'normal': 0, 'narrow': 4, 'wide': 0, 'moving': 8, 'double': 4, 'zigzag': 6, 'gap_change': 6}

def can_place_obstacle():
    """Cek apakah obstacle baru bisa ditempatkan"""
    if not obstacles:
        return True
    
    # Cek obstacle terakhir
    last_obstacle = obstacles[-1]
    last_x = last_obstacle['x']
    
    # Jarak dari obstacle terakhir ke sisi kanan layar
    distance_to_edge = WIDTH - last_x
    
    # Jika obstacle terakhir masih terlalu dekat dengan sisi kanan, jangan spawn baru
    if distance_to_edge < MIN_SPACING:
        return False
    
    return True

def get_safe_gap_position():
    """Dapatkan posisi gap yang aman"""
    if not obstacles:
        return random.randint(200, HEIGHT - 200)
    
    last_obstacle = obstacles[-1]
    last_gap_y = (last_obstacle['top_height'] + last_obstacle['gap'] // 2)
    
    # Coba beberapa posisi random
    for _ in range(3):
        new_gap_y = random.randint(200, HEIGHT - 200)
        
        # Jangan buat gap di posisi yang sama dengan obstacle sebelumnya
        if abs(new_gap_y - last_gap_y) > 60:  # Lebih dekat
            return new_gap_y
    
    # Fallback: posisi random biasa
    return random.randint(200, HEIGHT - 200)

def add_obstacle():
    global game_speed
    
    # Dapatkan weights berdasarkan score
    weights = get_obstacle_weights(score)
    obstacle_types = list(weights.keys())
    weight_values = [weights[obs_type] for obs_type in obstacle_types]
    
    # Pilih random obstacle type berdasarkan weights
    obstacle_type = random.choices(obstacle_types, weights=weight_values, k=1)[0]
    
    # Pastikan obstacle bisa ditempatkan
    if not can_place_obstacle():
        return
    
    config = OBSTACLE_TYPES[obstacle_type]
    
    # Difficulty scaling berdasarkan score
    gap_reduction = min(60, score * 1.0)  # Lebih pelan
    width_increase = min(10, score // 3)   # Lebih sedikit
    
    current_gap = max(180, config['gap'] - gap_reduction)
    current_width = config['width'] + width_increase
    current_speed_mult = config['speed_mult']
    
    # Dapatkan posisi gap
    gap_y = get_safe_gap_position()
    
    obstacle_data = {
        'x': WIDTH + current_width,
        'top_height': gap_y - current_gap // 2,
        'bottom_y': gap_y + current_gap // 2,
        'passed': False,
        'width': current_width,
        'gap': current_gap,
        'type': obstacle_type,
        'color': random.choice(OBSTACLE_COLORS),
        'speed_mult': current_speed_mult,
        'move_direction': random.choice([-1, 1]) if obstacle_type in ['moving', 'zigzag'] else 0,
        'move_speed': random.uniform(1.5, 2.2) if obstacle_type in ['moving', 'zigzag'] else 0,
        'move_range': random.randint(50, 90) if obstacle_type in ['moving', 'zigzag'] else 0,
        'original_y': gap_y if obstacle_type in ['moving', 'zigzag'] else 0,
        'gap_change_speed': random.uniform(0.5, 1.0) if obstacle_type == 'gap_change' else 0,
        'current_gap': current_gap if obstacle_type == 'gap_change' else 0,
        'min_gap': max(160, current_gap - 40) if obstacle_type == 'gap_change' else 0,
        'max_gap': min(300, current_gap + 40) if obstacle_type == 'gap_change' else 0,
        'gap_direction': 1 if obstacle_type == 'gap_change' else 0,
        'zigzag_counter': 0 if obstacle_type == 'zigzag' else 0
    }
    
    # Double obstacle
    if obstacle_type == 'double':
        obstacle_data['has_second'] = True
        obstacle_data['second_x'] = WIDTH + current_width + 220  # Lebih dekat
        obstacle_data['second_gap_y'] = get_safe_gap_position()
    
    obstacles.append(obstacle_data)

def reset_game():
    global ball_y, ball_speed, obstacles, score, game_over, game_speed, last_obstacle_time
    ball_y = HEIGHT // 2
    ball_speed = 0
    obstacles.clear()
    score = 0
    game_over = False
    game_speed = 5
    last_obstacle_time = pygame.time.get_ticks()
    add_obstacle()

def countdown():
    countdown_font = pygame.font.Font(None, 120)
    for i in range(3, 0, -1):
        screen.blit(bg_image, (0, 0))
        
        pygame.draw.circle(screen, (50, 50, 50), (WIDTH // 2, HEIGHT // 2), 80)
        pygame.draw.circle(screen, PRIMARY_COLOR, (WIDTH // 2, HEIGHT // 2), 75)
        
        count_text = countdown_font.render(str(i), True, TEXT_COLOR)
        text_rect = count_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        
        pulse = abs(pygame.time.get_ticks() % 1000 - 500) / 500
        size_factor = 1 + pulse * 0.3
        scaled_text = pygame.transform.scale(
            count_text, 
            (int(count_text.get_width() * size_factor), 
            int(count_text.get_height() * size_factor)))
        scaled_rect = scaled_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        
        screen.blit(scaled_text, scaled_rect)
        
        ready_text = FONT_SMALL.render("GET READY!", True, ACCENT_COLOR)
        screen.blit(ready_text, (WIDTH // 2 - ready_text.get_width() // 2, HEIGHT // 2 + 120))
        
        pygame.display.flip()
        pygame.time.delay(1000)

def input_name_screen():
    global player_name
    input_active = True
    input_box = pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 - 25, 400, 60)
    color_active = ACCENT_COLOR
    color_inactive = SECONDARY_COLOR
    color = color_inactive
    active = False

    while input_active:
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                sys.exit()
            if event.type == MOUSEBUTTONDOWN:
                active = input_box.collidepoint(event.pos)
                color = color_active if active else color_inactive
            if event.type == KEYDOWN:
                if active:
                    if event.key == K_RETURN and player_name.strip():
                        input_active = False
                    elif event.key == K_BACKSPACE:
                        player_name = player_name[:-1]
                    elif len(player_name) < 15:
                        player_name += event.unicode

        screen.blit(bg_image, (0, 0))
        
        title_text = FONT.render("FLAPPY GESTURE", True, TEXT_COLOR)
        subtitle_text = FONT_SMALL.render("Enter Your Name:", True, ACCENT_COLOR)
        
        screen.blit(title_text, (WIDTH // 2 - title_text.get_width() // 2, HEIGHT // 2 - 150))
        screen.blit(subtitle_text, (WIDTH // 2 - subtitle_text.get_width() // 2, HEIGHT // 2 - 80))
        
        pygame.draw.rect(screen, color, input_box, border_radius=15)
        pygame.draw.rect(screen, TEXT_COLOR, input_box, 3, border_radius=15)

        name_surface = FONT_INPUT.render(player_name, True, TEXT_COLOR)
        screen.blit(name_surface, (input_box.x + 20, input_box.y + 15))
        
        if active and pygame.time.get_ticks() % 1000 < 500:
            cursor_pos = FONT_INPUT.size(player_name)[0] + 25
            pygame.draw.line(screen, TEXT_COLOR, 
                            (input_box.x + cursor_pos, input_box.y + 15),
                            (input_box.x + cursor_pos, input_box.y + 45), 3)

        instruction_text = FONT_SMALL.render("Press ENTER to start", True, TEXT_COLOR)
        screen.blit(instruction_text, (WIDTH // 2 - instruction_text.get_width() // 2, HEIGHT // 2 + 60))

        pygame.display.flip()
        clock.tick(FPS)

# Main loop
running = True
reset_game()
input_name_screen()
countdown()

print("Game starting...")

while running:
    current_time = pygame.time.get_ticks()
    screen.blit(bg_image, (0, 0))

    for event in pygame.event.get():
        if event.type == QUIT:
            running = False
        if event.type == KEYDOWN:
            if event.key == K_SPACE and not game_over:
                ball_speed = jump_strength
            if event.key == K_r and game_over:
                reset_game()
                countdown()
            if event.key == K_q:
                running = False

    if not game_over:
        # Spawn obstacles lebih cepat
        spawn_frequency = max(1200, OBSTACLE_FREQUENCY - min(400, score * 25))  # Lebih cepat
        if current_time - last_obstacle_time > spawn_frequency:
            add_obstacle()
            last_obstacle_time = current_time

        # Camera and hand detection
        hand_detected = False
        if camera_available and hand_detector_available:
            try:
                ret, frame = cap.read()
                if ret:
                    hands, img = detector.findHands(frame, flipType=False)
                    
                    if hands:
                        lm_list = hands[0]['lmList']
                        if lm_list:
                            hand_detected = True
                            last_hand_time = current_time
                            hand_not_detected = False
                            ball_target_y = int(lm_list[8][1] / 480 * HEIGHT)
                            ball_target_y = max(ball_radius, min(HEIGHT - ball_radius, ball_target_y))
                            ball_y = ball_target_y
                    
                    frame_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    frame_surface = pygame.surfarray.make_surface(frame_rgb)
                    frame_surface = pygame.transform.rotate(pygame.transform.scale(frame_surface, (320, 240)), -90)
                    pygame.draw.rect(screen, PRIMARY_COLOR, (5, 5, 330, 250), 3, border_radius=10)
                    screen.blit(frame_surface, (10, 10))
                    
            except Exception as e:
                print(f"Camera/hand detection error: {e}")
                hand_detected = False

        # Jika hand tidak terdeteksi, gunakan gravity
        if not hand_detected:
            if current_time - last_hand_time > 2000:
                hand_not_detected = True
            ball_speed += gravity
            ball_y += ball_speed

        # Draw ball
        pygame.draw.circle(screen, (40, 40, 40), (ball_x + 3, ball_y + 3), ball_radius)
        pygame.draw.circle(screen, BALL_COLOR, (ball_x, ball_y), ball_radius)
        pygame.draw.circle(screen, (180, 180, 180), (ball_x, ball_y), ball_radius - 5)

        # Move and draw obstacles
        obstacles_to_remove = []
        for i, obs in enumerate(obstacles):
            # Gerakkan obstacle
            current_obstacle_speed = game_speed * obs['speed_mult']
            obs['x'] -= current_obstacle_speed
            
            # Handle different obstacle behaviors
            if obs['type'] == 'moving':
                obs['top_height'] += obs['move_direction'] * obs['move_speed']
                obs['bottom_y'] += obs['move_direction'] * obs['move_speed']
                
                if abs(obs['top_height'] - (obs['original_y'] - obs['gap'] // 2)) > obs['move_range']:
                    obs['move_direction'] *= -1
                    
            elif obs['type'] == 'zigzag':
                obs['zigzag_counter'] += 1
                if obs['zigzag_counter'] % 40 == 0:  # Ganti arah lebih sering
                    obs['move_direction'] *= -1
                
                obs['top_height'] += obs['move_direction'] * obs['move_speed'] * 1.4
                obs['bottom_y'] += obs['move_direction'] * obs['move_speed'] * 1.4
                    
            elif obs['type'] == 'gap_change':
                obs['current_gap'] += obs['gap_direction'] * obs['gap_change_speed']
                
                if obs['current_gap'] >= obs['max_gap'] or obs['current_gap'] <= obs['min_gap']:
                    obs['gap_direction'] *= -1
                
                current_center = (obs['top_height'] + obs['gap'] // 2)
                obs['top_height'] = current_center - obs['current_gap'] // 2
                obs['bottom_y'] = current_center + obs['current_gap'] // 2
                obs['gap'] = obs['current_gap']
            
            # Draw obstacles
            shadow_color = (20, 20, 20)
            main_color = obs['color']
            border_color = (50, 50, 50)
            
            # Top obstacle
            pygame.draw.rect(screen, shadow_color, 
                           (obs['x'] - 3, 0, obs['width'] + 3, obs['top_height'] + 3))
            pygame.draw.rect(screen, main_color, 
                           (obs['x'], 0, obs['width'], obs['top_height']))
            pygame.draw.rect(screen, border_color, 
                           (obs['x'], 0, obs['width'], obs['top_height']), 2)
            
            # Bottom obstacle
            pygame.draw.rect(screen, shadow_color, 
                           (obs['x'] - 3, obs['bottom_y'] - 3, obs['width'] + 3, HEIGHT))
            pygame.draw.rect(screen, main_color, 
                           (obs['x'], obs['bottom_y'], obs['width'], HEIGHT))
            pygame.draw.rect(screen, border_color, 
                           (obs['x'], obs['bottom_y'], obs['width'], HEIGHT), 2)
            
            # Double obstacle
            if obs['type'] == 'double' and obs['has_second']:
                obs['second_x'] -= current_obstacle_speed
                
                pygame.draw.rect(screen, shadow_color, 
                               (obs['second_x'] - 3, 0, obs['width'] + 3, obs['second_gap_y'] - obs['gap'] // 2 + 3))
                pygame.draw.rect(screen, main_color, 
                               (obs['second_x'], 0, obs['width'], obs['second_gap_y'] - obs['gap'] // 2))
                pygame.draw.rect(screen, border_color, 
                               (obs['second_x'], 0, obs['width'], obs['second_gap_y'] - obs['gap'] // 2), 2)
                
                pygame.draw.rect(screen, shadow_color, 
                               (obs['second_x'] - 3, obs['second_gap_y'] + obs['gap'] // 2 - 3, obs['width'] + 3, HEIGHT))
                pygame.draw.rect(screen, main_color, 
                               (obs['second_x'], obs['second_gap_y'] + obs['gap'] // 2, obs['width'], HEIGHT))
                pygame.draw.rect(screen, border_color, 
                               (obs['second_x'], obs['second_gap_y'] + obs['gap'] // 2, obs['width'], HEIGHT), 2)
            
            # Check scoring
            if not obs['passed'] and obs['x'] + obs['width'] < ball_x:
                obs['passed'] = True
                score += 1
                game_speed += 0.02
            
            # Remove off-screen obstacles
            if obs['x'] < -obs['width'] * 2:
                obstacles_to_remove.append(i)
                
            # Check collision
            ball_rect = pygame.Rect(ball_x - ball_radius + 8, ball_y - ball_radius + 8, 
                                   ball_radius * 2 - 16, ball_radius * 2 - 16)
            
            top_rect = pygame.Rect(obs['x'] + 8, 0, obs['width'] - 16, obs['top_height'])
            bottom_rect = pygame.Rect(obs['x'] + 8, obs['bottom_y'], obs['width'] - 16, HEIGHT)
            
            collision = ball_rect.colliderect(top_rect) or ball_rect.colliderect(bottom_rect)
            
            if obs['type'] == 'double' and obs['has_second']:
                second_top_rect = pygame.Rect(obs['second_x'] + 8, 0, obs['width'] - 16, obs['second_gap_y'] - obs['gap'] // 2)
                second_bottom_rect = pygame.Rect(obs['second_x'] + 8, obs['second_gap_y'] + obs['gap'] // 2, obs['width'] - 16, HEIGHT)
                collision = (collision or ball_rect.colliderect(second_top_rect) or 
                           ball_rect.colliderect(second_bottom_rect))
            
            if collision:
                game_over = True
        
        # Remove obstacles
        for i in sorted(obstacles_to_remove, reverse=True):
            obstacles.pop(i)
            
        # Check boundaries
        if ball_y < ball_radius or ball_y > HEIGHT - ball_radius:
            game_over = True

        # UI elements
        score_bg = pygame.Rect(WIDTH - 220, 5, 215, 40)
        pygame.draw.rect(screen, (0, 0, 0, 128), score_bg, border_radius=10)
        pygame.draw.rect(screen, PRIMARY_COLOR, score_bg, 2, border_radius=10)
        
        score_text = FONT_SMALL.render(f"Score: {score}", True, TEXT_COLOR)
        screen.blit(score_text, (WIDTH - 210, 15))
        
        name_bg = pygame.Rect(10, HEIGHT - 50, 200, 40)
        pygame.draw.rect(screen, (0, 0, 0, 128), name_bg, border_radius=10)
        pygame.draw.rect(screen, ACCENT_COLOR, name_bg, 2, border_radius=10)
        
        name_text = FONT_SMALL.render(player_name, True, TEXT_COLOR)
        screen.blit(name_text, (20, HEIGHT - 45))
        
        if hand_not_detected and camera_available:
            hand_bg = pygame.Rect(WIDTH // 2 - 210, 5, 420, 40)
            pygame.draw.rect(screen, (80, 0, 0, 128), hand_bg, border_radius=10)
            pygame.draw.rect(screen, WARNING_COLOR, hand_bg, 2, border_radius=10)
            
            hand_status = FONT_SMALL.render("SHOW HAND TO CAMERA!", True, WARNING_COLOR)
            screen.blit(hand_status, (WIDTH // 2 - hand_status.get_width() // 2, 15))

        if not camera_available:
            control_text = FONT_SMALL.render("Use SPACE to jump", True, WARNING_COLOR)
            screen.blit(control_text, (WIDTH // 2 - control_text.get_width() // 2, HEIGHT - 100))

    else:
        # Game over screen
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        panel_rect = pygame.Rect(WIDTH // 2 - 250, HEIGHT // 2 - 200, 500, 400)
        pygame.draw.rect(screen, BACKGROUND_COLOR, panel_rect, border_radius=20)
        pygame.draw.rect(screen, PRIMARY_COLOR, panel_rect, 4, border_radius=20)
        
        over_text = FONT.render("GAME OVER", True, ACCENT_COLOR)
        screen.blit(over_text, (WIDTH // 2 - over_text.get_width() // 2, HEIGHT // 2 - 150))
        
        player_text = FONT_SMALL.render(f"Player: {player_name}", True, TEXT_COLOR)
        screen.blit(player_text, (WIDTH // 2 - player_text.get_width() // 2, HEIGHT // 2 - 70))
        
        total_score_text = FONT.render(f"{score}", True, WARNING_COLOR)
        screen.blit(total_score_text, (WIDTH // 2 - total_score_text.get_width() // 2, HEIGHT // 2 - 20))
        
        score_label = FONT_SMALL.render("FINAL SCORE", True, TEXT_COLOR)
        screen.blit(score_label, (WIDTH // 2 - score_label.get_width() // 2, HEIGHT // 2 + 40))
        
        restart_text = FONT_SMALL.render("Press R to Restart", True, TEXT_COLOR)
        quit_text = FONT_SMALL.render("Press Q to Quit", True, TEXT_COLOR)
        
        screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2 + 120))
        screen.blit(quit_text, (WIDTH // 2 - quit_text.get_width() // 2, HEIGHT // 2 + 160))

    pygame.display.flip()
    clock.tick(FPS)

if camera_available:
    cap.release()
pygame.quit()
sys.exit()