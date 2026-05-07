const API_BASE = "http://127.0.0.1:5000"

function getToken(){
return localStorage.getItem("agri_token") || ""
}

function getUsername(){
return localStorage.getItem("agri_user") || ""
}

function setMessage(id, text, type){
const target = document.getElementById(id)
target.innerHTML = text
target.className = `message ${type}`
}

function setBackendStatus(text, state){
const status = document.getElementById("backendStatus")
if(!status){
return
}
const dotClass = state === "online" ? "online" : state === "offline" ? "offline" : "checking"
status.innerHTML = `<span class="dot ${dotClass}"></span><span>${text}</span>`
}

function setButtonLoading(buttonId, loadingText, isLoading){
const button = document.getElementById(buttonId)
if(!button){
return
}
if(isLoading){
button.dataset.originalText = button.innerText
button.innerText = loadingText
button.disabled = true
return
}
button.innerText = button.dataset.originalText || button.innerText
button.disabled = false
}

function toggleDashboard(){
const hasToken = !!getToken()
document.getElementById("authSection").classList.toggle("hidden", hasToken)
document.getElementById("dashboardSection").classList.toggle("hidden", !hasToken)
document.getElementById("userBox").classList.toggle("hidden", !hasToken)
document.getElementById("welcomeUser").innerText = hasToken ? `Welcome, ${getUsername()}` : ""
}

function checkBackend(){
setBackendStatus("Checking Backend...", "checking")
fetch(`${API_BASE}/`, {method: "GET"})
.then(res => {
if(!res.ok){
throw new Error("down")
}
setBackendStatus("Backend Connected", "online")
})
.catch(() => setBackendStatus("Backend Not Reachable", "offline"))
}

function authHeaders(){
return {
"Authorization": `Bearer ${getToken()}`
}
}

function handleUnauthorized(status, targetId){
if(status === 401){
logout()
setMessage(targetId, "Session expired. Please login again.", "error")
return true
}
return false
}

function registerUser(){
const username = document.getElementById("registerUsername").value.trim()
const password = document.getElementById("registerPassword").value.trim()

if(!username || !password){
setMessage("authResult", "Enter username and password", "error")
return
}

setButtonLoading("registerBtn", "Creating...", true)

fetch(`${API_BASE}/auth/register`, {
method: "POST",
headers: {"Content-Type": "application/json"},
body: JSON.stringify({username, password})
})
.then(res => res.json().then(data => ({ok: res.ok, data})))
.then(({ok, data}) => {
if(!ok){
setMessage("authResult", data.error || "Registration failed", "error")
return
}
setMessage("authResult", "Registration successful, now login", "success")
})
.catch(() => setMessage("authResult", "Backend not reachable", "error"))
.finally(() => setButtonLoading("registerBtn", "Creating...", false))
}

function loginUser(){
const username = document.getElementById("loginUsername").value.trim()
const password = document.getElementById("loginPassword").value.trim()

if(!username || !password){
setMessage("authResult", "Enter username and password", "error")
return
}

setButtonLoading("loginBtn", "Signing in...", true)

fetch(`${API_BASE}/auth/login`, {
method: "POST",
headers: {"Content-Type": "application/json"},
body: JSON.stringify({username, password})
})
.then(res => res.json().then(data => ({ok: res.ok, data})))
.then(({ok, data}) => {
if(!ok){
setMessage("authResult", data.error || "Login failed", "error")
return
}
localStorage.setItem("agri_token", data.token)
localStorage.setItem("agri_user", data.username)
setMessage("authResult", "Login successful", "success")
toggleDashboard()
})
.catch(() => setMessage("authResult", "Backend not reachable", "error"))
.finally(() => setButtonLoading("loginBtn", "Signing in...", false))
}

function logout(){
localStorage.removeItem("agri_token")
localStorage.removeItem("agri_user")
toggleDashboard()
setMessage("authResult", "Logged out successfully", "loading")
}

function uploadDisease(){
let file = document.getElementById("image").files[0]

if(!file){
setMessage("diseaseResult", "Please choose an image", "error")
return
}

let form = new FormData()
form.append("image",file)
setMessage("diseaseResult", "Detecting...", "loading")
setButtonLoading("diseaseBtn", "Detecting...", true)

fetch(`${API_BASE}/disease`, {
method:"POST",
headers: authHeaders(),
body:form
})
.then(res=>res.json().then(data => ({ok: res.ok, status: res.status, data})))
.then(({ok, status, data})=>{
if(handleUnauthorized(status, "diseaseResult")){
return
}
if(!ok){
setMessage("diseaseResult", data.error || "Request failed", "error")
return
}
const confidence = typeof data.confidence === "number"
? `${(data.confidence * 100).toFixed(1)}%`
: "N/A"

const top = Array.isArray(data.top_predictions)
? data.top_predictions
.map(item => `${item.label} (${(item.confidence * 100).toFixed(1)}%)`)
.join(" | ")
: "N/A"

const advice = data.advice || "No advice available"
const summary = `Disease: ${data.disease}<br>Confidence: ${confidence}<br>Top-3: ${top}<br>Advice: ${advice}`
setMessage("diseaseResult", summary, "success")
})
.catch(()=> setMessage("diseaseResult", "Backend not reachable", "error"))
.finally(() => setButtonLoading("diseaseBtn", "Detecting...", false))
}

function getIrrigation(){
const city = document.getElementById("city").value.trim()
if(!city){
setMessage("irrigationResult", "Enter city name", "error")
return
}

setMessage("irrigationResult", "Checking weather...", "loading")
setButtonLoading("irrigationBtn", "Checking...", true)

fetch(`${API_BASE}/irrigation?city=${encodeURIComponent(city)}`, {
method: "GET",
headers: authHeaders()
})
.then(res=>res.json().then(data => ({ok: res.ok, status: res.status, data})))
.then(({ok, status, data})=>{
if(handleUnauthorized(status, "irrigationResult")){
return
}
if(!ok){
setMessage("irrigationResult", data.error || "Request failed", "error")
return
}
setMessage("irrigationResult", data.advice, "success")
})
.catch(()=> setMessage("irrigationResult", "Backend not reachable", "error"))
.finally(() => setButtonLoading("irrigationBtn", "Checking...", false))
}

function getMarketPrice(){
const month = document.getElementById("month").value.trim()
if(!month){
setMessage("marketResult", "Enter month from 1 to 12", "error")
return
}

setMessage("marketResult", "Predicting...", "loading")
setButtonLoading("marketBtn", "Predicting...", true)

fetch(`${API_BASE}/market?month=${encodeURIComponent(month)}`, {
method: "GET",
headers: authHeaders()
})
.then(res=>res.json().then(data => ({ok: res.ok, status: res.status, data})))
.then(({ok, status, data})=>{
if(handleUnauthorized(status, "marketResult")){
return
}
if(!ok){
setMessage("marketResult", data.error || "Request failed", "error")
return
}
setMessage("marketResult", `Predicted price: ${data.predicted_price.toFixed(2)}`, "success")
})
.catch(()=> setMessage("marketResult", "Backend not reachable", "error"))
.finally(() => setButtonLoading("marketBtn", "Predicting...", false))
}

document.getElementById("registerPassword").addEventListener("keydown", (event) => {
if(event.key === "Enter"){
registerUser()
}
})

document.getElementById("loginPassword").addEventListener("keydown", (event) => {
if(event.key === "Enter"){
loginUser()
}
})

document.getElementById("city").addEventListener("keydown", (event) => {
if(event.key === "Enter"){
getIrrigation()
}
})

document.getElementById("month").addEventListener("keydown", (event) => {
if(event.key === "Enter"){
getMarketPrice()
}
})

toggleDashboard()
checkBackend()