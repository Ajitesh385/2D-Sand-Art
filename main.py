import pygame
import random
import math

# --- Constants ---
# Screen dimensions
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
CELL_SIZE = 5  # Size of each sand particle and grid cell

# Grid dimensions (derived from screen and cell size)
GRID_WIDTH = SCREEN_WIDTH // CELL_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // CELL_SIZE

# Colors
SKY_BLUE = (135, 206, 235)
# Sand color palette - we'll use these for different sand types
SAND_COLORS_PALETTE = [
    (210, 180, 140),  # Classic Sand
    (255, 100, 100),  # Reddish Sand
    (100, 255, 100),  # Greenish Sand (less realistic, but fun)
    (100, 100, 255),  # Bluish Sand
    (255, 255, 100),  # Yellow Sand
]
BLACK = (0, 0, 0)

# Simulation states for grid cells
EMPTY = 0
# Sand types will be 1, 2, 3, ... corresponding to SAND_COLORS_PALETTE indices + 1

# Gravity Field Parameters
GRAVITY_PULL_RADIUS = 150  # Pixels: sand further than this won't be affected
GRAVITY_ALIGNMENT_THRESHOLD = 0.02 # Minimum alignment (dot product) for pull to take effect

# --- Helper Functions ---
def create_empty_grid():
    """Creates a 2D list representing the simulation grid, initialized to EMPTY."""
    grid = [[EMPTY for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    return grid

def draw_grid(screen, grid, drain_active): # Added drain_active parameter
    """Draws the current state of the grid onto the screen."""
    screen.fill(SKY_BLUE)  # Fill background
    for r_idx, row in enumerate(grid):
        for c_idx, cell_value in enumerate(row):
            rect = pygame.Rect(c_idx * CELL_SIZE, r_idx * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            if cell_value > EMPTY:  # If it's any type of sand
                # Get color from palette (cell_value is 1-based index)
                color_index = cell_value - 1
                color = SAND_COLORS_PALETTE[color_index % len(SAND_COLORS_PALETTE)] # Modulo for safety
                pygame.draw.rect(screen, color, rect)
            elif drain_active and r_idx == GRID_HEIGHT - 1: # If cell is EMPTY, drain is active, and it's the bottom row
                pygame.draw.rect(screen, BLACK, rect) # Visual cue for open drain

def add_sand(grid, mouse_x, mouse_y, sand_type_value, brush_size=5):
    """Adds sand particles of a specific type to the grid around the mouse position."""
    grid_x = mouse_x // CELL_SIZE
    grid_y = mouse_y // CELL_SIZE

    # Add sand in a small square brush
    for r_offset in range(-brush_size // 2, brush_size // 2 + 1):
        for c_offset in range(-brush_size // 2, brush_size // 2 + 1):
            r, c = grid_y + r_offset, grid_x + c_offset
            # Check bounds and if the cell is empty (optional: allow overwriting)
            if 0 <= r < GRID_HEIGHT and 0 <= c < GRID_WIDTH:
                grid[r][c] = sand_type_value


def update_sand_physics(grid, gravity_field_active, gravity_field_pos, drain_active): # Added drain_active
    """
    Updates the position of sand particles based on gravity, an optional pull field, and drain.
    Iterates from bottom-up to correctly simulate falling in one pass.
    """
    # Standard sand physics (falling and gravity pull)
    for r in range(GRID_HEIGHT - 2, -1, -1):  # Iterate from second to last row up to the top
        col_indices = list(range(GRID_WIDTH))
        random.shuffle(col_indices)

        for c in col_indices:
            if grid[r][c] > EMPTY:
                sand_type_to_move = grid[r][c]
                possible_moves = []

                # 1. Gravity Field Influence
                if gravity_field_active and gravity_field_pos:
                    particle_center_x = c * CELL_SIZE + CELL_SIZE / 2
                    particle_center_y = r * CELL_SIZE + CELL_SIZE / 2
                    grav_x, grav_y = gravity_field_pos
                    delta_x = grav_x - particle_center_x
                    delta_y = grav_y - particle_center_y
                    distance = math.sqrt(delta_x**2 + delta_y**2)

                    if 0 < distance < GRAVITY_PULL_RADIUS:
                        best_grav_move_candidate = None
                        max_alignment = -2
                        for dr_grav in [-1, 0, 1]:
                            for dc_grav in [-1, 0, 1]:
                                if dr_grav == 0 and dc_grav == 0: continue
                                next_r_grav, next_c_grav = r + dr_grav, c + dc_grav
                                if 0 <= next_r_grav < GRID_HEIGHT and \
                                   0 <= next_c_grav < GRID_WIDTH and \
                                   grid[next_r_grav][next_c_grav] == EMPTY:
                                    move_vec_x, move_vec_y = dc_grav, dr_grav
                                    norm_pull_dx, norm_pull_dy = delta_x / distance, delta_y / distance
                                    alignment = (move_vec_x * norm_pull_dx) + (move_vec_y * norm_pull_dy)
                                    if alignment > max_alignment:
                                        max_alignment = alignment
                                        best_grav_move_candidate = (next_r_grav, next_c_grav)
                        if best_grav_move_candidate and max_alignment > GRAVITY_ALIGNMENT_THRESHOLD:
                            preference = 7 + max_alignment * 3
                            possible_moves.append((best_grav_move_candidate[0], best_grav_move_candidate[1], preference))

                # 2. Standard Natural Falling Logic
                if r + 1 < GRID_HEIGHT and grid[r + 1][c] == EMPTY:
                    if not any(m[0] == r + 1 and m[1] == c for m in possible_moves):
                        possible_moves.append((r + 1, c, 10))
                
                if r + 1 < GRID_HEIGHT and grid[r+1][c] > EMPTY : 
                    can_fall_left = (c > 0 and grid[r + 1][c - 1] == EMPTY)
                    can_fall_right = (c < GRID_WIDTH - 1 and grid[r + 1][c + 1] == EMPTY)
                    if can_fall_left and not any(m[0] == r + 1 and m[1] == c - 1 for m in possible_moves):
                        possible_moves.append((r + 1, c - 1, 5))
                    if can_fall_right and not any(m[0] == r + 1 and m[1] == c + 1 for m in possible_moves):
                        possible_moves.append((r + 1, c + 1, 5))
                
                # 3. Decide and Make the Move
                if possible_moves:
                    possible_moves.sort(key=lambda x: x[2], reverse=True)
                    best_pref_score = possible_moves[0][2]
                    top_choices = [move for move in possible_moves if move[2] == best_pref_score]
                    chosen_move = random.choice(top_choices)
                    grid[r][c] = EMPTY
                    grid[chosen_move[0]][chosen_move[1]] = sand_type_to_move
    
    # Drain logic: Apply after all other movements
    if drain_active:
        for c_drain in range(GRID_WIDTH):
            # If there's sand on the bottom row, remove it
            if grid[GRID_HEIGHT - 1][c_drain] > EMPTY:
                grid[GRID_HEIGHT - 1][c_drain] = EMPTY
                        
    return grid


# --- Main Simulation Function ---
def main():
    """Main function to run the sand simulation."""
    pygame.init()

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Sand Sim - 'C' Color | RMB Gravity | 'D' Drain | 'R' Reset") # Updated caption
    clock = pygame.time.Clock()
    grid = create_empty_grid()

    running = True
    left_mouse_button_down = False
    right_mouse_button_down = False
    gravity_field_active = False
    gravity_field_pos = None
    drain_active = False # New state for drain
    
    current_sand_color_idx = 0

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            # Mouse button events
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    left_mouse_button_down = True
                elif event.button == 3:
                    right_mouse_button_down = True
                    gravity_field_active = True
                    gravity_field_pos = event.pos
            
            if event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1: 
                    left_mouse_button_down = False
                elif event.button == 3:
                    right_mouse_button_down = False
                    gravity_field_active = False
                    gravity_field_pos = None
            
            if event.type == pygame.MOUSEMOTION:
                if right_mouse_button_down:
                    gravity_field_pos = event.pos
            
            # Keyboard events
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_c:
                    current_sand_color_idx = (current_sand_color_idx + 1) % len(SAND_COLORS_PALETTE)
                if event.key == pygame.K_r:
                    grid = create_empty_grid()
                if event.key == pygame.K_d: # 'D' key pressed
                    drain_active = True
            
            if event.type == pygame.KEYUP:
                if event.key == pygame.K_d: # 'D' key released
                    drain_active = False


        if left_mouse_button_down:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            add_sand(grid, mouse_x, mouse_y, current_sand_color_idx + 1, brush_size=5)

        # Update simulation logic, passing drain_active
        grid = update_sand_physics(grid, gravity_field_active, gravity_field_pos, drain_active)

        # Drawing, passing drain_active
        draw_grid(screen, grid, drain_active)
        pygame.display.flip()

        clock.tick(60)

    pygame.quit()

if __name__ == '__main__':
    main()
