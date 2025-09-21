
import streamlit as st
import requests
import json
import time

# Configuration
# FASTAPI_URL = "http://localhost:8000/api/v1/chatbot"
FASTAPI_URL="https://haibot1-bcc8htd7caepe9cb.australiaeast-01.azurewebsites.net/api/v1/chatbot"
HEADERS = {"Content-Type": "application/json"}  # Initialize without token, will be updated with JWT

# Title and layout
st.title("Haibot AI Chatbot Demo")
st.write("Interact with the chatbot using the /chat and /chat/stream endpoints.")

# Input for JWT token
st.subheader("Authentication")
jwt_token = st.text_area("Enter your JWT Token:", "your_token_here", height=100)
if jwt_token and jwt_token != "your_token_here":
    HEADERS["Authorization"] = f"Bearer {jwt_token}"

# Input for user message
user_message = st.text_input("Enter your message:", "How long does the onboarding process take?")

# Buttons for chat and stream
col1, col2 = st.columns(2)
with col1:
    if st.button("Send Chat"):
        if user_message:
            payload = {"messages": [{"role": "user", "content": user_message}]}
            try:
                response = requests.post(f"{FASTAPI_URL}/chat", headers=HEADERS, json=payload)
                if response.status_code == 200:
                    result = response.json()
                    st.session_state.messages = result.get("messages", [])
                    st.write("**Chat Response:**")
                    for msg in st.session_state.messages:
                        st.write(f"{msg['role'].capitalize()}: {msg['content']}")
                else:
                    st.error(f"Error: {response.status_code} - {response.text}")
            except Exception as e:
                st.error(f"Request failed: {str(e)}")


with col2:
    if st.button("Stream Chat"):
        if user_message:
            payload = {"messages": [{"role": "user", "content": user_message}]}
            try:
                with st.spinner("Streaming response..."):
                    response = requests.post(
                        f"{FASTAPI_URL}/chat/stream", 
                        headers=HEADERS, 
                        json=payload, 
                        stream=True, 
                        timeout=180
                    )
                    
                    print(f"Response status: {response.status_code}")
                    print(f"Response headers: {response.headers}")
                    
                    if response.status_code == 200:
                        # Initialize session state messages if not exists
                        if "messages" not in st.session_state:
                            st.session_state.messages = []
                        
                        # Add user message to session state
                        st.session_state.messages.append({
                            "role": "user", 
                            "content": user_message
                        })
                        
                        st.write("**Streaming Response:**")
                        
                        # Create a container for the streaming response
                        response_container = st.container()
                        
                        message_content = ""
                        
                        try:
                            # Process streaming response
                            for line in response.iter_lines(decode_unicode=True):
                                if line:
                                    print(f"Raw line: {repr(line)}")  # Debug with repr to see exact content
                                    
                                    # Handle different SSE line formats
                                    if line.startswith("data: "):
                                        data_str = line[6:]  # Remove "data: " prefix
                                        
                                        # Skip empty data or [DONE] signals
                                        if not data_str.strip() or data_str.strip() == "[DONE]":
                                            continue
                                            
                                        try:
                                            data = json.loads(data_str)
                                            print(f"Parsed data: {data}")
                                            
                                            # Handle different response formats
                                            content_delta = ""
                                            
                                            # Check various possible response formats
                                            if "delta" in data:
                                                if "content" in data["delta"]:
                                                    content_delta = data["delta"]["content"]
                                                elif "message" in data["delta"] and "content" in data["delta"]["message"]:
                                                    content_delta = data["delta"]["message"]["content"]
                                            elif "content" in data:
                                                content_delta = data["content"]
                                            elif "message" in data and "content" in data["message"]:
                                                content_delta = data["message"]["content"]
                                            
                                            # Update content if we got a delta
                                            if content_delta:
                                                message_content += content_delta
                                                
                                                # Update the display in real-time
                                                with response_container:
                                                    st.markdown(f"**Assistant:** {message_content}")
                                                
                                                # Small delay to make streaming visible
                                                time.sleep(0.01)
                                            
                                            # Check for completion signals
                                            is_done = (
                                                data.get("done", False) or 
                                                data.get("finished", False) or
                                                (data.get("delta", {}).get("finish_reason") is not None)
                                            )
                                            
                                            if is_done:
                                                print("Stream completed")
                                                break
                                                
                                        except json.JSONDecodeError as json_err:
                                            print(f"JSON decode error: {json_err} for line: {data_str}")
                                            # If it's not JSON, might be plain text
                                            if data_str.strip() and not data_str.strip().startswith("{"):
                                                message_content += data_str
                                                with response_container:
                                                    st.markdown(f"**Assistant:** {message_content}")
                                            continue
                                            
                                    elif line.strip() == "":
                                        # Handle empty lines (SSE delimiter)
                                        continue
                                    elif not line.startswith("data:") and line.strip():
                                        # Handle lines that might be plain text without SSE format
                                        print(f"Non-SSE line: {line}")
                                        # You might want to handle this case depending on your server
                                        
                        except Exception as stream_err:
                            print(f"Streaming error: {stream_err}")
                            st.error(f"Streaming error: {str(stream_err)}")
                        
                        # Add the complete message to session state
                        if message_content:
                            st.session_state.messages.append({
                                "role": "assistant", 
                                "content": message_content
                            })
                            print(f"Final message added: {message_content}")
                        
                        # Success message
                        st.success("Streaming completed!")
                        
                        # Force a rerun to update the chat history display
                        st.rerun()
                        
                    else:
                        st.error(f"Error: {response.status_code} - {response.text}")
                        
            except requests.exceptions.RequestException as e:
                st.error(f"Request failed: {str(e)}")
                print(f"Request Exception: {e}")
            except Exception as e:
                st.error(f"Unexpected error: {str(e)}")
                print(f"Unexpected Exception: {e}")

# Additional buttons for get_all_chat and clear_all_chat
col3, col4 = st.columns(2)
with col3:
    if st.button("Get All Chat"):
        try:
            response = requests.get(f"{FASTAPI_URL}/messages", headers=HEADERS)
            if response.status_code == 200:
                result = response.json()
                st.session_state.messages = result.get("messages", [])
                st.write("**All Chat History:**")
                for msg in st.session_state.messages:
                    st.write(f"{msg['role'].capitalize()}: {msg['content']}")
            else:
                st.error(f"Error: {response.status_code} - {response.text}")
        except Exception as e:
            st.error(f"Request failed: {str(e)}")

with col4:
    if st.button("Clear All Chat"):
        try:
            response = requests.delete(f"{FASTAPI_URL}/messages", headers=HEADERS)
            if response.status_code == 200:
                st.session_state.messages = []
                st.success("Chat history cleared successfully")
            else:
                st.error(f"Error: {response.status_code} - {response.text}")
        except Exception as e:
            st.error(f"Request failed: {str(e)}")

# Display chat history
if "messages" in st.session_state and st.session_state.messages:
    st.write("**Chat History:**")
    for msg in st.session_state.messages:
        st.write(f"{msg['role'].capitalize()}: {msg['content']}")
