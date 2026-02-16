from app import app
from flask import request, jsonify
from model.salestrade_model import SalestradeDBHandler
from Library.GetLogger import GetLogger
from main import SeleniumHandler
import threading
import time

# Global variable to track bot execution status
bot_execution_status = {
    "is_running": False,
    "is_finished": False,
    "message": ""
}

# Function to start the bot
def start_bot():
    global bot_execution_status
    try:
        bot_execution_status["is_finished"] = False
        bot_execution_status["is_running"] = True
        bot_execution_status["message"] = "Bot execution started, Please wait for the notification once it's finished...."
        bot = SeleniumHandler()
        bot.start_process()
        bot_execution_status["is_running"] = False
        bot_execution_status["is_finished"] = True
        bot_execution_status["message"] = "Bot execution finished successfully."
        print("Bot Execution Finished!")
    except Exception as e:
        bot_execution_status["is_running"] = False
        bot_execution_status["is_finished"] = False
        bot_execution_status["message"] = f"Bot execution failed: {e}"
        print(f"Failed to Start Bot... {e}")

@app.route("/salestrade/start_bot", methods=["GET"])
def start_bot_route():    
    # Start the bot in a separate thread so it doesn't block the response
    thread = threading.Thread(target=start_bot)
    thread.start()
    return jsonify({"message": bot_execution_status["message"]}), 200

@app.route("/salestrade/bot_status", methods=["GET"])
def bot_status():
    # Polling endpoint to check the bot status
    return jsonify(bot_execution_status), 200

@app.route("/salestrade/<trade>", methods=["GET", "POST"])
def salestrade(trade):
    # if bot_execution_status["is_finished"] and not bot_execution_status["is_running"]: 
        # Call load_config to reload the config and update variables
        db_handler = SalestradeDBHandler()
        db_handler.load_config()  # This will update DATABASE_URL, max_date, log_filepath, etc
        data = request.form.to_dict()
        return db_handler.salestrade_model(data, trade)
    
    # elif not bot_execution_status["is_finished"] and bot_execution_status["is_running"]:
    #     return jsonify({"message": "Bot is being Executed, Please Wait a few minutes..."}), 400
    
    # elif not bot_execution_status["is_finished"] and not bot_execution_status["is_running"]:
    #     return jsonify({"error": "Bot Execution was not finished properly, Please try again."}), 500
    
    # else:
    #     return jsonify({"message": "Download Document Bot is running, Please wait a few minutes..."}), 409

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=9000)
