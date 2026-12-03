from fastapi import FastAPI, Response, status, Request
import redis
import requests
from fastapi.middleware.cors import CORSMiddleware
import time

app = FastAPI()

origins = [
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from pydantic import BaseModel

ai_service_config = {"url" : 'http://127.0.0.1:8001/transcribe', 
            "headers" : {'Content-Type': 'application/json'},
            }

r = redis.Redis(
    host='localhost',
    port=6379, 
    password='aaa')


class LoginRequest (BaseModel) : 
    username : str 
    password : str

@app.post("/login")
def validate_password(req : LoginRequest, response : Response): 
    user_login = r.get(req.username.lower() + "_login")
    if user_login and req.password == user_login.decode() : 
        return "ok"
    
    response.status_code = status.HTTP_400_BAD_REQUEST
    return "not ok"
class StartInterviewRequest (BaseModel) : 
    details : str
    jd : str
    username : str

@app.post("/startInterview") # button click - "start the interview"
def start_interview(req : StartInterviewRequest, response : Response): 
    
    # calling ai
    # ai_response = {'videoPath' : 'videoQuestion.mp4'} #TODO - remove
   
    ai_request = {
        "username" : req.username, 
        "details" : req.details, 
        "jd" : req.jd, 
        "state" : "BEGIN"
    }

    ai_response = requests.post(ai_service_config['url'], headers=ai_service_config['headers'], params=ai_request,timeout=120.0).json()

    #resetting new redis state for the username
    r.set(req.username + '_videoPath', ai_response['videoPath'])
    r.set(req.username + '_isFeedback', "false")

    return "ok"


@app.get('/getvideoPath/{username}')
def start_interview(username) : 
    path = r.get(username + '_videoPath').decode()
    feedback = r.get(username + '_isFeedback').decode()
    feedbackPage = True if feedback == "true" else False
    return {"path" : path, "feedbackPage" : feedbackPage}



# BEGIN ->> take jd and details 
# INTERVIEW ->> read audo
# END ->> read audio (make sure the audo processed is feedback)
class SendResponse (BaseModel) : 
    username : str
    state : str

@app.post('/sendResponse')
def send_response(req : SendResponse):
    #AI already knows the audioPath of user's recording

    # ai_request = {
    #     "username" : req.username, 
    #     "state" : req.state
    # }
    # ai_response = requests.post(ai_service_config['url'], headers=ai_service_config['headers'], json=ai_request).json()
    ai_response = {'videoPath' : 'videoQuestion.mp4'} #TODO - remove

    r.set(req.username + '_videoPath', ai_response['videoPath'])
    if req.state == 'END' : r.set(req.username + '_isFeedback', "true")

    return "ok"


'''
Todod frontend - 

1. Save the audio that's recorded (done)
2. Make a request here after the audio is saved (done)
    2.a - Implement the loader while the response is being recieved
4. Introduce an end button with the same functionality
3. Implement the looping video while the person is listening

'''
