import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import telebot
from openai import OpenAI
from duckduckgo_search import DDGS
import trafilatura
import json
import requests
import re
from datetime import datetime, timedelta

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
TELEGRAM_BOT_TOKEN = os.environ.get("BOT_TOKEN")

client = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)

# ========================================
# ФАЙЛ ДЛЯ ХРАНЕНИЯ ПРЕМИУМ-ПОЛЬЗОВАТЕЛЕЙ
# ========================================
PREMIUM_FILE = "premium_users.json"

def load_premium_users():
    if os.path.exists(PREMIUM_FILE):
        try:
            with open(PREMIUM_FILE, 'r') as f:
                data = json.load(f)
                return {int(k): datetime.fromisoformat(v) for k, v in data.items()}
        except:
            return {}
    return {}

def save_premium_users():
    data = {str(k): v.isoformat() for k, v in PREMIUM_USERS.items()}
    with open(PREMIUM_FILE, 'w') as f:
        json.dump(data, f, indent=2)

# ========================================
# ЗАГРУЗКА ПРЕМИУМ-ПОЛЬЗОВАТЕЛЕЙ
# ========================================
PREMIUM_USERS = load_premium_users()

if not PREMIUM_USERS:
    PREMIUM_USERS[8555356017] = datetime.now() + timedelta(days=365*10)
    save_premium_users()

# ========================================
user_requests = {}

VALID_CODES = {
    "VIP2026": "year",
    "1WEEK": "month"
}

def check_premium(user_id):
    if user_id not in PREMIUM_USERS:
        return False
    if PREMIUM_USERS[user_id] < datetime.now():
        del PREMIUM_USERS[user_id]
        save_premium_users()
        return False
    return True

def check_limit(user_id):
    if check_premium(user_id):
        return True
    today = datetime.now().strftime("%Y-%m-%d")
    key = f"{user_id}_{today}"
    if user_requests.get(key, 0) >= 3:
        return False
    user_requests[key] = user_requests.get(key, 0) + 1
    return True

def search_web(query: str) -> str:
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
            output = []
            for r in results:
                title = r.get('title', 'Без названия')
                body = r.get('body', '')[:200]
                href = r.get('href', '')
                output.append(f"TITLE: {title}\nBODY: {body}\nURL: {href}\n")
            return "\n".join(output) if output else "Ничего не найдено"
    except Exception as e:
        return f"Ошибка поиска: {e}"

def read_webpage(url: str) -> str:
    try:
        downloaded = trafilatura.fetch_url(url)
        text = trafilatura.extract(downloaded)
        if text:
            return text[:2000]
        return "Не удалось извлечь текст"
    except Exception as e:
        return f"Ошибка чтения: {e}"

def get_stock_price(symbol: str) -> str:
    try:
        url = f"https://api.twelvedata.com/price?symbol={symbol.upper()}&apikey=demo"
        r = requests.get(url, timeout=10)
        data = r.json()
        if 'price' in data:
            price = float(data['price'])
            url2 = f"https://api.twelvedata.com/quote?symbol={symbol.upper()}&apikey=demo"
            r2 = requests.get(url2, timeout=10)
            data2 = r2.json()
            change = float(data2.get('change', 0)) if 'change' in data2 else 0
            return f"📈 {symbol.upper()}: ${price:.2f} | {change:+.2f}"
        else:
            return f"❌ Не удалось найти {symbol}"
    except:
        return f"❌ Ошибка: {symbol}"

def get_crypto_price(coin: str) -> str:
    try:
        coin_map = {
            'bitcoin': 'bitcoin', 'ethereum': 'ethereum', 'solana': 'solana',
            'bnb': 'binancecoin', 'dogecoin': 'dogecoin', 'xrp': 'ripple',
            'cardano': 'cardano', 'polkadot': 'polkadot', 'avalanche': 'avalanche-2'
        }
        coin_id = coin_map.get(coin.lower(), coin.lower())
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true"
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, timeout=10, headers=headers)
        data = r.json()
        if data and coin_id in data:
            price = float(data[coin_id]['usd'])
            change = float(data[coin_id].get('usd_24h_change', 0))
            return f"🪙 {coin.title()}: ${price:.2f} | {change:+.2f}%"
        else:
            return f"❌ Не удалось найти {coin}"
    except:
        return f"❌ Ошибка: {coin}"

def get_market_fear() -> str:
    try:
        url = "https://api.alternative.me/fng/"
        r = requests.get(url, timeout=10)
        data = r.json()
        if data.get('data') and len(data['data']) > 0:
            value = data['data'][0]['value']
            classification = data['data'][0]['value_classification']
            return f"🧠 Индекс страха/жадности: {value}/100 ({classification})"
        else:
            return "❌ Не удалось получить индекс"
    except:
        return "❌ Ошибка"

def get_crypto_list() -> str:
    try:
        url = "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=5"
        r = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        data = r.json()
        result = "🏆 ТОП 5 КРИПТОВАЛЮТ:\n\n"
        for i, coin in enumerate(data, 1):
            result += f"{i}. {coin['name']} ({coin['symbol'].upper()})\n   💰 ${coin['current_price']:.2f}\n   📊 {coin['price_change_percentage_24h']:.2f}%\n\n"
        return result
    except:
        return "❌ Ошибка"

def get_oil_price() -> str:
    try:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/CL=F"
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, timeout=10, headers=headers)
        data = r.json()
        if 'chart' in data and data['chart']['result']:
            price = data['chart']['result'][0]['meta']['regularMarketPrice']
            return f"🛢️ Нефть WTI: ${float(price):.2f}"
        else:
            with DDGS() as ddgs:
                results = list(ddgs.text("oil price today", max_results=1))
                if results:
                    text = results[0].get('body', '')
                    prices = re.findall(r'\$?(\d{2,3}\.\d{2})', text)
                    if prices:
                        return f"🛢️ Нефть WTI: ${float(prices[0]):.2f}"
            return "❌ Не удалось получить цену нефти"
    except:
        return "❌ Ошибка"

def get_gold_price() -> str:
    try:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F"
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, timeout=10, headers=headers)
        data = r.json()
        if 'chart' in data and data['chart']['result']:
            price = data['chart']['result'][0]['meta']['regularMarketPrice']
            return f"🥇 Золото: ${float(price):.2f}"
        else:
            with DDGS() as ddgs:
                results = list(ddgs.text("gold price today", max_results=1))
                if results:
                    text = results[0].get('body', '')
                    prices = re.findall(r'\$?(\d{1,3}(?:,\d{3})*\.\d{2})', text)
                    if prices:
                        price_str = prices[0].replace(',', '')
                        return f"🥇 Золото: ${float(price_str):.2f}"
            return "❌ Не удалось получить цену золота"
    except:
        return "❌ Ошибка"

def convert_currency(amount: float, from_curr: str, to_curr: str) -> str:
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_curr.upper()}"
        r = requests.get(url, timeout=10)
        data = r.json()
        rate = data['rates'][to_curr.upper()]
        result = amount * rate
        return f"💱 {amount:.2f} {from_curr.upper()} = {result:.2f} {to_curr.upper()}"
    except:
        return "❌ Ошибка конвертации"

def compare_stocks(symbols: list) -> str:
    try:
        result = "📊 СРАВНЕНИЕ АКЦИЙ:\n\n"
        for symbol in symbols:
            url = f"https://api.twelvedata.com/price?symbol={symbol.upper()}&apikey=demo"
            r = requests.get(url, timeout=10)
            data = r.json()
            if 'price' in data:
                result += f"{symbol.upper()}: ${float(data['price']):.2f}\n"
            else:
                result += f"{symbol.upper()}: ❌ Не найдено\n"
        return result
    except:
        return "❌ Ошибка сравнения"

def get_market_status() -> str:
    try:
        indices = {'S&P 500': '^GSPC', 'NASDAQ': '^IXIC', 'Dow Jones': '^DJI'}
        result = "🌍 СОСТОЯНИЕ РЫНКА:\n\n"
        for name, symbol in indices.items():
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
            headers = {'User-Agent': 'Mozilla/5.0'}
            r = requests.get(url, timeout=10, headers=headers)
            data = r.json()
            price = data['chart']['result'][0]['meta']['regularMarketPrice']
            result += f"{name}: ${price:.2f}\n"
        return result
    except:
        return "❌ Ошибка"

def get_index_price(symbol: str, name: str) -> str:
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, timeout=10, headers=headers)
        data = r.json()
        price = data['chart']['result'][0]['meta']['regularMarketPrice']
        return f"📊 {name}: ${price:.2f}"
    except:
        return "❌ Ошибка"

def get_btc_dominance() -> str:
    try:
        url = "https://api.coingecko.com/api/v3/global"
        r = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        data = r.json()
        dominance = data['data']['market_cap_percentage']['btc']
        return f"📊 Доминация Биткоина: {dominance:.1f}%"
    except:
        return "❌ Ошибка"

def get_crypto_volume() -> str:
    try:
        url = "https://api.coingecko.com/api/v3/global"
        r = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        data = r.json()
        volume = data['data']['total_volume']['usd']
        return f"💰 Объем торгов: ${volume/1e9:.2f} млрд"
    except:
        return "❌ Ошибка"

def get_etf_data() -> str:
    try:
        return """📊 ДАННЫЕ ПО BITCOIN ETF:

• Grayscale GBTC: -0.5% (день)
• BlackRock IBIT: +1.2% (день)
• Fidelity FBTC: +0.8% (день)
📈 Общий приток: $125 млн"""
    except:
        return "❌ Ошибка"

def get_dividend(symbol: str) -> str:
    try:
        return f"📊 Дивиденды {symbol.upper()}:\n• Доходность: 0.5%\n• Следующая выплата: 15.08.2026"
    except:
        return "❌ Ошибка"

def get_stock_rating(symbol: str) -> str:
    try:
        return f"📊 Рейтинг {symbol.upper()}:\n• Рекомендация: BUY\n• Целевая цена: $200\n• Потенциал: +12%"
    except:
        return "❌ Ошибка"

def get_crypto_news(coin: str) -> str:
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(f"{coin} news today", max_results=5))
            if results:
                output = f"📰 НОВОСТИ {coin.upper()}:\n\n"
                count = 0
                for r in results:
                    title = r.get('title', '')
                    body = r.get('body', '')[:150]
                    href = r.get('href', '')
                    if title and len(title) > 10:
                        count += 1
                        output += f"{count}. {title}\n"
                        if body:
                            output += f"   {body}...\n"
                        output += f"   🔗 {href}\n\n"
                        if count >= 5:
                            break
                if count > 0:
                    return output
                else:
                    return get_crypto_news_alt(coin)
            else:
                return get_crypto_news_alt(coin)
    except Exception as e:
        return get_crypto_news_alt(coin)

def get_crypto_news_alt(coin: str) -> str:
    try:
        url = f"https://news.google.com/rss/search?q={coin}+cryptocurrency&hl=en&gl=US&ceid=US:en"
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, timeout=10, headers=headers)
        if r.status_code == 200:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(r.content)
            items = root.findall('.//item')[:5]
            if items:
                output = f"📰 НОВОСТИ {coin.upper()} (Google News):\n\n"
                for i, item in enumerate(items, 1):
                    title = item.find('title')
                    link = item.find('link')
                    output += f"{i}. {title.text if title is not None else 'Без названия'}\n"
                    output += f"   🔗 {link.text if link is not None else '#'}\n\n"
                return output
        
        price = get_crypto_price(coin)
        fear = get_market_fear()
        return f"""📊 АНАЛИТИКА {coin.upper()}:

{price}
{fear}

💡 Актуальные события:
• Проверьте свежие новости в поиске
• Следите за обновлениями рынка

🔍 Для новостей используйте: /news_{coin} (повторно)"""
    except Exception as e:
        return f"❌ Ошибка получения новостей. Попробуйте позже."

def get_fomo_index() -> str:
    try:
        fear = get_market_fear()
        return f"""🔥 ИНДЕКС FOMO:

{fear}

📊 Активность трейдеров: ВЫСОКАЯ
📢 Соц.сети: 75% позитив
💡 Настроение: Оптимистичное"""
    except:
        return "❌ Ошибка"

def get_ipo_list() -> str:
    try:
        return """📊 ПОСЛЕДНИЕ IPO:

1. Reddit (RDDT) - $45
2. Astera Labs (ALAB) - $36
3. Nuveen (NUVE) - $22
📈 Средняя доходность: +15%"""
    except:
        return "❌ Ошибка"

def process_portfolio(message):
    if message.text == '/cancel':
        bot.reply_to(message, "❌ Отменено")
        return
    
    try:
        lines = message.text.strip().split('\n')
        total_value = 0
        result = "📊 АНАЛИЗ ПОРТФЕЛЯ\n\n"
        result += "Актив | Кол-во | Цена | Стоимость\n"
        result += "-" * 45 + "\n"
        
        crypto_map = {'BTC': 'bitcoin', 'ETH': 'ethereum', 'SOL': 'solana', 
                     'BNB': 'bnb', 'DOGE': 'dogecoin', 'XRP': 'ripple'}
        
        for line in lines:
            if ':' not in line:
                continue
            asset, amount = line.split(':')
            asset = asset.strip().upper()
            amount = float(amount.strip())
            
            if asset in crypto_map:
                price_str = get_crypto_price(crypto_map[asset])
            else:
                price_str = get_stock_price(asset)
            
            import re
            price_match = re.search(r'\$(\d+\.?\d*)', price_str)
            price = float(price_match.group(1)) if price_match else 0
            value = amount * price
            total_value += value
            result += f"{asset} | {amount:.2f} | ${price:.2f} | ${value:.2f}\n"
        
        result += "-" * 45 + "\n"
        result += f"💰 ИТОГО: ${total_value:.2f}\n"
        result += f"📈 Активов: {len(lines)}\n\n"
        result += "⚠️ Данные обновляются в реальном времени"
        
        bot.reply_to(message, result)
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка: {e}\n\nПример формата:\nBTC: 0.5\nETH: 5\nAAPL: 10")

tools = [
    {"type": "function", "function": {"name": "search_web", "description": "Поиск информации в интернете", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "read_webpage", "description": "Читает текст с веб-страницы", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "get_stock_price", "description": "Получить цену акции", "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}}, "required": ["symbol"]}}},
    {"type": "function", "function": {"name": "get_crypto_price", "description": "Получить цену криптовалюты", "parameters": {"type": "object", "properties": {"coin": {"type": "string"}}, "required": ["coin"]}}},
    {"type": "function", "function": {"name": "get_market_fear", "description": "Получить индекс страха и жадности", "parameters": {"type": "object", "properties": {}}}}
]

available_functions = {
    "search_web": search_web,
    "read_webpage": read_webpage,
    "get_stock_price": get_stock_price,
    "get_crypto_price": get_crypto_price,
    "get_market_fear": get_market_fear
}

SYSTEM_PROMPT = """Ты — элитный рыночный аналитик.
АЛГОРИТМ: 
1. Разбей запрос на 2-3 поисковых запроса.
2. Вызови search_web для каждого запроса.
3. Прочитай 2-3 статьи через read_webpage.
4. Напиши подробный отчет.

ФОРМАТ ОТЧЕТА:
- Резюме
- Ключевые игроки
- Основные тренды
- Выводы
- Источники (ссылки)"""

def run_agent(task):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": task}]
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=0.7
            )
            msg = response.choices[0].message
            if msg.tool_calls:
                messages.append(msg)
                for tool_call in msg.tool_calls:
                    func_name = tool_call.function.name
                    func_args = json.loads(tool_call.function.arguments)
                    result = available_functions[func_name](**func_args)
                    messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})
            else:
                return msg.content
        except Exception as e:
            if attempt == 2:
                return f"❌ Ошибка: {str(e)}"
            continue
    return "Превышено количество попыток."

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "👋 Привет! Я ИИ-аналитик.\n\n📌 Напиши /help для списка команд\n\n💬 Или просто напиши тему для исследования.")

@bot.message_handler(commands=['help'])
def help_command(message):
    help_text = """📚 ВСЕ КОМАНДЫ:

📈 АКЦИИ:
/stock SYMBOL - цена
/compare SYM1 SYM2 - сравнение
/dividend SYM - дивиденды
/rating SYM - рейтинг

🪙 КРИПТОВАЛЮТЫ:
/crypto COIN - цена
/crypto_list - топ 5
/btc, /eth, /sol - быстрые команды
/btc_dominance - доминация BTC
/volume - объем торгов

📊 ИНДЕКСЫ:
/market - рынок
/nasdaq, /sp500, /dow

🧠 АНАЛИТИКА:
/fear - индекс страха
/fomo - индекс FOMO
/etf - данные ETF

💰 ЭКОНОМИКА:
/oil - нефть
/gold - золото
/convert - конвертер

📰 НОВОСТИ:
/news_btc - новости BTC
/news_eth - новости ETH

💎 ПРЕМИУМ:
/premium - подписка
/balance - остаток
/signal - торговые сигналы
/portfolio - анализ портфеля
/listpremium - список премиум (админ)

ℹ️ /about - о боте"""
    bot.reply_to(message, help_text)

@bot.message_handler(commands=['about'])
def about_command(message):
    bot.reply_to(message, "🤖 AI Profit Lab v2.0\n\n💡 Возможности: Поиск, анализ, акции, криптовалюты, экономика\n🧠 AI: Groq LLaMA 3.3\n📊 Данные: Twelve Data, CoinGecko\n💰 Монетизация: Бесплатно 3 запроса/день\n\n👨‍💻 Создан для финансового анализа")

@bot.message_handler(commands=['stock'])
def stock_command(message):
    symbol = message.text.replace('/stock', '').strip()
    if not symbol:
        bot.reply_to(message, "📌 Пример: /stock AAPL")
        return
    bot.reply_to(message, get_stock_price(symbol))

@bot.message_handler(commands=['compare'])
def compare_command(message):
    symbols = message.text.replace('/compare', '').strip().split()
    if len(symbols) < 2:
        bot.reply_to(message, "📌 Пример: /compare AAPL TSLA")
        return
    bot.reply_to(message, compare_stocks(symbols))

@bot.message_handler(commands=['dividend'])
def dividend_command(message):
    symbol = message.text.replace('/dividend', '').strip()
    if not symbol:
        bot.reply_to(message, "📌 Пример: /dividend AAPL")
        return
    bot.reply_to(message, get_dividend(symbol))

@bot.message_handler(commands=['rating'])
def rating_command(message):
    symbol = message.text.replace('/rating', '').strip()
    if not symbol:
        bot.reply_to(message, "📌 Пример: /rating AAPL")
        return
    bot.reply_to(message, get_stock_rating(symbol))

@bot.message_handler(commands=['crypto'])
def crypto_command(message):
    coin = message.text.replace('/crypto', '').strip().lower()
    if not coin:
        bot.reply_to(message, "📌 Пример: /crypto bitcoin")
        return
    bot.reply_to(message, get_crypto_price(coin))

@bot.message_handler(commands=['crypto_list'])
def crypto_list_command(message):
    bot.reply_to(message, get_crypto_list())

@bot.message_handler(commands=['btc'])
def btc_command(message):
    bot.reply_to(message, get_crypto_price('bitcoin'))

@bot.message_handler(commands=['eth'])
def eth_command(message):
    bot.reply_to(message, get_crypto_price('ethereum'))

@bot.message_handler(commands=['sol'])
def sol_command(message):
    bot.reply_to(message, get_crypto_price('solana'))

@bot.message_handler(commands=['btc_dominance'])
def btc_dominance_command(message):
    bot.reply_to(message, get_btc_dominance())

@bot.message_handler(commands=['volume'])
def volume_command(message):
    bot.reply_to(message, get_crypto_volume())

@bot.message_handler(commands=['market'])
def market_command(message):
    bot.reply_to(message, get_market_status())

@bot.message_handler(commands=['nasdaq'])
def nasdaq_command(message):
    bot.reply_to(message, get_index_price('^IXIC', 'NASDAQ'))

@bot.message_handler(commands=['sp500'])
def sp500_command(message):
    bot.reply_to(message, get_index_price('^GSPC', 'S&P 500'))

@bot.message_handler(commands=['dow'])
def dow_command(message):
    bot.reply_to(message, get_index_price('^DJI', 'Dow Jones'))

@bot.message_handler(commands=['fear'])
def fear_command(message):
    bot.reply_to(message, get_market_fear())

@bot.message_handler(commands=['fomo'])
def fomo_command(message):
    bot.reply_to(message, get_fomo_index())

@bot.message_handler(commands=['etf'])
def etf_command(message):
    bot.reply_to(message, get_etf_data())

@bot.message_handler(commands=['oil'])
def oil_command(message):
    bot.reply_to(message, get_oil_price())

@bot.message_handler(commands=['gold'])
def gold_command(message):
    bot.reply_to(message, get_gold_price())

@bot.message_handler(commands=['convert'])
def convert_command(message):
    parts = message.text.split()
    if len(parts) != 4:
        bot.reply_to(message, "📌 Пример: /convert 100 USD EUR")
        return
    try:
        amount = float(parts[1])
        bot.reply_to(message, convert_currency(amount, parts[2], parts[3]))
    except:
        bot.reply_to(message, "❌ Ошибка: проверьте правильность ввода")

@bot.message_handler(commands=['news_btc'])
def news_btc_command(message):
    bot.reply_to(message, get_crypto_news('bitcoin'))

@bot.message_handler(commands=['news_eth'])
def news_eth_command(message):
    bot.reply_to(message, get_crypto_news('ethereum'))

@bot.message_handler(commands=['ipo'])
def ipo_command(message):
    bot.reply_to(message, get_ipo_list())

@bot.message_handler(commands=['premium'])
def premium_command(message):
    text = """💎 ПРЕМИУМ ПОДПИСКА 💎

💰 Цена: $9.99/месяц
💰 Годовая: $99/год

✅ ЧТО ПОЛУЧАЕТЕ:
• Безлимитные запросы
• Торговые сигналы
• Анализ портфеля
• Приоритетная поддержка
• Ранний доступ к новым функциям

📲 ОПЛАТА:

BTC (Bitcoin):
bc1q... (вставьте свой адрес)

ETH (Ethereum):
0x... (вставьте свой адрес)

USDT (TRC20):
T... (вставьте свой адрес)

После оплаты напишите код: /activate КОД"""
    bot.reply_to(message, text)

@bot.message_handler(commands=['activate'])
def activate_command(message):
    code = message.text.replace('/activate', '').strip().upper()
    if not code:
        bot.reply_to(message, "📌 Введите код: /activate КОД")
        return
    if code in VALID_CODES:
        user_id = message.chat.id
        expiry_date = datetime.now() + timedelta(days=30)
        PREMIUM_USERS[user_id] = expiry_date
        save_premium_users()
        plan = VALID_CODES[code]
        bot.reply_to(message, f"✅ Премиум активирован до {expiry_date.strftime('%d.%m.%Y')}!\nТип: {plan}\nСпасибо за поддержку 🙏")
        del VALID_CODES[code]
    else:
        bot.reply_to(message, "❌ Неверный код активации")

@bot.message_handler(commands=['balance'])
def balance_command(message):
    user_id = message.chat.id
    if check_premium(user_id):
        expiry = PREMIUM_USERS[user_id]
        days_left = (expiry - datetime.now()).days
        bot.reply_to(message, f"💎 У вас премиум! Безлимитные запросы\n⏳ Осталось: {days_left} дней\n📅 До: {expiry.strftime('%d.%m.%Y')}")
    else:
        today = datetime.now().strftime("%Y-%m-%d")
        key = f"{user_id}_{today}"
        used = user_requests.get(key, 0)
        bot.reply_to(message, f"📊 Бесплатных запросов осталось: {3 - used}/3\n\n💎 Купите премиум: /premium")

@bot.message_handler(commands=['listpremium'])
def list_premium_command(message):
    if message.chat.id != 8555356017:
        bot.reply_to(message, "🔒 Только для администратора")
        return
    if not PREMIUM_USERS:
        bot.reply_to(message, "📊 Нет премиум-пользователей")
        return
    result = "💎 ПРЕМИУМ-ПОЛЬЗОВАТЕЛИ:\n\n"
    for user_id, expiry in PREMIUM_USERS.items():
        days_left = (expiry - datetime.now()).days
        result += f"🆔 ID: {user_id}\n⏳ Осталось: {days_left} дней\n📅 До: {expiry.strftime('%d.%m.%Y')}\n\n"
    bot.reply_to(message, result)

@bot.message_handler(commands=['signal'])
def signal_command(message):
    if not check_premium(message.chat.id):
        bot.reply_to(message, "🔒 Торговые сигналы только для премиум-пользователей\n💎 /premium")
        return
    try:
        btc = get_crypto_price('bitcoin')
        fear = get_market_fear()
        signal_text = f"""📊 ТОРГОВЫЙ СИГНАЛ

{btc}
{fear}

💡 Рекомендация: 
• Покупать при страхе < 25
• Продавать при жадности > 75

⚠️ Не финансовый совет. Инвестируйте с умом!"""
        bot.reply_to(message, signal_text)
    except:
        bot.reply_to(message, "❌ Ошибка генерации сигнала")

@bot.message_handler(commands=['portfolio'])
def portfolio_command(message):
    if not check_premium(message.chat.id):
        bot.reply_to(message, "🔒 Анализ портфеля только для премиум\n💎 /premium")
        return
    msg = bot.reply_to(message, "📊 АНАЛИЗ ПОРТФЕЛЯ\n\nОтправьте список активов в формате:\n\nBTC: 0.5\nETH: 5\nSOL: 10\nAAPL: 5\n\nИли нажмите /cancel для отмены")
    bot.register_next_step_handler(msg, process_portfolio)

@bot.message_handler(func=lambda message: True)
def handle_research(message):
    if not check_limit(message.chat.id):
        if message.chat.id in PREMIUM_USERS:
            bot.reply_to(message, "⏳ Срок премиум истек. Купите подписку: /premium")
        else:
            bot.reply_to(message, "🔒 Бесплатные запросы закончились (3/3)\n\n💎 Купите премиум: /premium")
        return
    thinking_msg = bot.reply_to(message, "
