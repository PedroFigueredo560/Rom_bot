import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
import asyncio
import requests
from bs4 import BeautifulSoup
import re
import time

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

def get_html(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0m; Win64; x64)AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f'Erro ao acessar o site: {e}')
        return None
        
def extrair_links(html, jogo=None, console=None):
    if not html:
        print('HTML não encontrado')
        return[]
    
    soup = BeautifulSoup(html, 'html.parser')
    result = []
    
    for item in soup.find_all('a', href=True):
        texto_link = item.get_text().lower()
        url_link = item['href']
        
        plataforma_encontrada = 'Não informada'
        
        match_nome = True if not jogo else jogo.lower() in texto_link
        match_console = True if not console else console.lower() in texto_link
        
        if match_nome and match_console:
            if '/roms/' in url_link and not any(ext in url_link for ext in ['.exe', '.msi', '.bat']):
                url_parts = url_link.split('/')
                if len(url_parts)>4:
                    plataforma_encontrada = url_parts[4].replace('-', ' ').title()
                
                result.append({
                    'nome': item.get_text().strip(),
                    'url': url_link,
                    'plataforma': plataforma_encontrada
                })
        
    return result[:10]
    
def links_paginas(jogo, console = None):
    todos_links = []
    
    if console == None:
        console = 'browse-all-roms'
    
    for page in range(1, 5+1): 
        if page == 1:
            busca = f'https://romsfun.com/{console}/?q={jogo}'
        else:
            busca = f'https://romsfun.com/{console}/page/{page}/?q={jogo}'
        
        print(f'Buscando na página: {page}: url:{busca}')
        html = get_html(busca)
        
        if not html:
            print('Não tem html')
            break
        
        if console == 'browse-all-roms':
            links_pagina = extrair_links(html, jogo, console=None)
        else:
            links_pagina = extrair_links(html, jogo, console)
        
        if not links_pagina:
            break
            
        todos_links.extend(links_pagina)
        
        time.sleep(1.5)
    
    return todos_links

@bot.event
async def on_ready():
    print(f'Bot logado como {bot.user}')
    
@bot.command(name='buscar')
async def buscar(ctx, *, args):
    parts = args.split()
    if len(parts) > 1:
        console = parts[-1]
        jogo = ' '.join(parts[:-1])
    else:
        console = None
        jogo = args
    
    await ctx.send(f'Vasculhando rede por **{jogo}** no console **{console or 'Geral'}**...')
    
    links = links_paginas(jogo, console)
    
    if links:
        links_unicos = {l['url']: l for l in links}.values()
        
        embed = discord.Embed(title=f'Resultados para: {jogo}', color=0x00ff00)
        
        for link in links_unicos:
            for i in range(1, 10):
                info = f'**Console:** {link.get('plataforma', 'N/A')}\n[Download]({link['url']})'
                
                embed.add_field(name=link['nome'], value=info, inline=False)
            
            await ctx.send(embed=embed)
    else:
        await ctx.send('Nenhum link encontrado')

bot.run(os.getenv('bot_token'))