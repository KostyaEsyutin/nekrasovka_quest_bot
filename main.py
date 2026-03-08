import json
import re
import logging
import game
import pymorphy2
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, ConversationHandler, \
    CommandHandler, ContextTypes, MessageHandler, filters

morph = pymorphy2.MorphAnalyzer()

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
# set higher logging level for httpx to avoid all GET and POST requests being logged
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

start_text = '''
Привет, {}!
Мы – пёс Тишка и попугай Степаныч из мультфильма «Бюро находок». 
Мы расследуем забавные и криминальные случаи, связанные с пропажей вещей. 
Именно поэтому библиотека имени Некрасова попросила нас помочь – из библиотеки пропало что-то очень ценное. 
Но мы не сможем справиться без вас, детективы! Давайте узнаем, что именно пропало!
 
А если что-то пойдёт не так – просто начни расследование заново, нажав на кнопку в меню слева.  
'''


# Define a few command handlers. These usually take the two arguments update and
# context.
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""

    user = update.effective_user
    with open('logs.json', 'r') as logs:
        logs_data = json.load(logs)

    if user.id not in logs_data.keys():
        logs_data.update({user.id: 0})
    else:
        logs_data[user.id] = 0

    with open('logs.json', 'w') as logs:
        json.dump(logs_data, logs)

    keyboard = [
        [InlineKeyboardButton("Начать расследование 🕵️", callback_data="start_game")],
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_photo(r"Картинки\1.jpg", caption=start_text.format(user.full_name),
                                     reply_markup=reply_markup)
    await update.effective_chat.unpin_all_messages()


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    await update.message.reply_text("Help!")


async def reply_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    input_message = re.sub(r'[^\w\s]', '', morph.parse(update.message.text)[0].normal_form)

    with open('logs.json', 'r') as logs:
        user_logs = json.load(logs)
    step = user_logs[str(update.effective_user.id)]

    if (input_message in game.game_dict.keys() and
            (game.game_dict[input_message]['step'] == step or game.game_dict[input_message]['feedback_step'] == step)):
        if game.game_dict[input_message]['new_person'] == 1:
            button_text = game.game_dict[input_message]['button_text']
            keyboard = [
                [InlineKeyboardButton(button_text, callback_data=game.game_dict[input_message]['callback'])],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_photo(game.game_dict[input_message]['photo'],
                                             caption=game.game_dict[input_message]['message_text'],
                                             reply_markup=reply_markup)
        if game.game_dict[input_message]['new_person'] == 0:
            await update.message.reply_photo(game.game_dict[input_message]['photo'],
                                             caption=game.game_dict[input_message]['message_text'])
            with open('logs.json', 'r') as logs:
                logs_data = json.load(logs)

            logs_data.update({update.effective_user.id: game.game_dict[input_message]['next_step']})

            with open('logs.json', 'w') as logs:
                json.dump(logs_data, logs)

    elif input_message in game.game_dict.keys() and game.game_dict[input_message]['step'] != step:
        await update.message.reply_text('Что-то из другой вселенной...')

    else:
        if game.game_dict[f'feedback {step}']['hint'] == 0:
            await update.message.reply_text(game.game_dict[f'feedback {step}']['message_text'])
        if game.game_dict[f'feedback {step}']['hint'] == 1:
            with open('logs.json', 'r') as logs:
                logs_data = json.load(logs)

            logs_data.update({update.effective_user.id: game.game_dict[f'feedback {step}']['step']})

            with open('logs.json', 'w') as logs:
                json.dump(logs_data, logs)

            keyboard = [
                [InlineKeyboardButton('Шерлок, дай подсказку', callback_data='hint')],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(game.game_dict[f'feedback {step}']['message_text'],
                                            reply_markup=reply_markup)


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Parses the CallbackQuery and updates the message text."""
    query = update.callback_query
    event = query.data

    await query.edit_message_reply_markup()

    if event == 'stop_game':
        await query.message.reply_text(game.game_dict[event]['message_text'])
    elif event == 'hint':
        with open('logs.json', 'r') as logs:
            user_logs = json.load(logs)
        step = user_logs[str(update.effective_user.id)]
        await query.message.reply_text(game.game_dict[f'feedback {step}']['hint_text'])
    elif event == 'start_game':
        button_text = game.game_dict[event]['button_text']
        keyboard = [
            [InlineKeyboardButton(button_text, callback_data=game.game_dict[event]['callback'])],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text(game.game_dict[event]['message_text'], reply_markup=reply_markup)
    elif event.find('meeting') != -1:
        button_text = game.game_dict[event]['button_text']
        keyboard = [
            [InlineKeyboardButton(button_text, callback_data=game.game_dict[event]['callback'])],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_photo(game.game_dict[event]['photo'],
                                        caption=game.game_dict[event]['message_text'],
                                        reply_markup=reply_markup)
    else:
        if game.game_dict[event]['photo'] is not None:
            await query.message.reply_photo(game.game_dict[event]['photo'],
                                            caption=game.game_dict[event]['message_text'])
        else:
            await query.message.reply_text(game.game_dict[event]['message_text'])

        with open('logs.json', 'r') as logs:
            logs_data = json.load(logs)

        logs_data.update({update.effective_user.id: game.game_dict[event]['step']})

        with open('logs.json', 'w') as logs:
            json.dump(logs_data, logs)


def main() -> None:
    """Start the bot."""
    # Create the Application and pass it your bot's token.
    application = Application.builder().token("6974518550:AAF2tP_fQ3gdJw4N7EXf1VOhdmd0SFiGsG8").build()

    # on different commands - answer in Telegram
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))

    application.add_handler(CallbackQueryHandler(button))

    # on non command i.e message - echo the message on Telegram
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply_message))

    # Run the bot until the user presses Ctrl-C
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
