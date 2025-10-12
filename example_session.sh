#!/bin/bash

# Example session demonstrating a complete feedback flow
# This script runs a 6-turn conversation to completion

BASE_URL="http://localhost:8000"
API_KEY="test-123456789012345678901234567890"
SESSION_ID="demo-session-$(date +%s)"
CUSTOMER_ID="demo-customer-001"

echo "========================================="
echo "Turn Engine - Example Session"
echo "========================================="
echo "Session ID: $SESSION_ID"
echo "Customer ID: $CUSTOMER_ID"
echo ""

# Function to make API call
make_turn() {
    local message="$1"
    local turn_num="$2"
    
    echo "Turn $turn_num: User says: \"$message\""
    
    response=$(curl -s -X POST "$BASE_URL/turn" \
        -H "X-Api-Key: $API_KEY" \
        -H "Content-Type: application/json" \
        -d "{
            \"session_id\": \"$SESSION_ID\",
            \"customer_id\": \"$CUSTOMER_ID\",
            \"user_message\": \"$message\"
        }")
    
    assistant_text=$(echo "$response" | jq -r '.assistant_text')
    done=$(echo "$response" | jq -r '.done')
    actions=$(echo "$response" | jq -r '.actions')
    
    echo "Assistant: $assistant_text"
    echo "Done: $done"
    echo "Actions: $actions"
    echo ""
    
    sleep 1
}

# Turn 1: Start
make_turn "start" 1

# Turn 2: Describe task
make_turn "I was trying to export my customer data to CSV" 2

# Turn 3: Describe issue
make_turn "The export kept timing out and failing" 3

# Turn 4: Describe impact
make_turn "It's blocking my work completely, I can't proceed" 4

# Turn 5: Time cost
make_turn "I've wasted about 2 hours on this" 5

# Turn 6: Workarounds
make_turn "I tried smaller batches but nothing worked" 6

# Turn 7: NPS score
make_turn "I'd rate it a 3 out of 10" 7

# Turn 8: NPS reason
make_turn "This export issue is really frustrating and blocking my work" 8

# Turn 9: Resolution preference
make_turn "I need someone to call me back in 15 minutes" 9

# Turn 10: Email
make_turn "My email is demo@example.com" 10

# Turn 11: Consent
make_turn "Yes, you can contact me" 11

echo "========================================="
echo "Session Complete!"
echo "========================================="
echo ""
echo "Fetching final session state..."
echo ""

curl -s -X GET "$BASE_URL/session/$SESSION_ID" \
    -H "X-Api-Key: $API_KEY" | jq '.'

echo ""
echo "========================================="
echo "To delete this session, run:"
echo "curl -X DELETE $BASE_URL/session/$SESSION_ID -H \"X-Api-Key: $API_KEY\""
echo "========================================="

