import math
import minescript

# Write a message to the chat that only you can see:
print("Hello, world!") # Same as minescript.echo()

# Write a chat message that other players can see:
minescript.chat("Hello, everyone!")

# Get your player's current position:
x, y, z = map(math.floor, minescript.player_position())

# Set the block directly beneath your player:
minescript.execute(f"setblock {x} {y - 1} {z} yellow_concrete")

# Print the type of block at a particular location:
print(minescript.getblock(x, y, z))

# Display the contents of your inventory:
for item_stack in minescript.player_inventory():
    print(item_stack.item)

# Display the names of nearby entities:
for entity in minescript.entities():
    print(entity.name)

# Display data of targeted block
block = minescript.player_get_targeted_block()
print(f"Position: {block.position}")
print(f"Distance: {block.distance}")
print(f"Side: {block.side}")
print(f"Type: {block.type}")
