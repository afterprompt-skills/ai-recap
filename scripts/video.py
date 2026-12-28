"""Turn a finished AI Recap HTML into a vertical story video (1080x1920 MP4).

  video.py --check                 show whether the video tools are ready
  video.py --setup                 install the video tools in one folder, once
  video.py recap.html story.mp4    make the video

Run --setup only after the user agrees. It uses a private folder and changes
nothing else. Deleting that folder removes everything it installed. Making the
video itself works offline and sends nothing anywhere.
"""
import argparse, asyncio, os, shutil, subprocess, sys, tempfile, venv
from pathlib import Path

HOME = Path(os.environ.get('AI_RECAP_VIDEO_HOME') or Path.home()/'.ai-recap-video').absolute()
PYTHON = HOME/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
READY = HOME/'ready.txt'
PACKAGES = ['playwright','imageio-ffmpeg']
FPS, WORKERS = 30, 4
os.environ['PLAYWRIGHT_BROWSERS_PATH'] = str(HOME/'browsers')

# Same size as a card on screen in height, widened to 9:16, so the header stays where it is.
CSS = '''html,body{margin:0!important;overflow:hidden!important}
#phone{position:fixed!important;inset:0!important;width:405px!important;height:720px!important;border-radius:0!important;box-shadow:none!important;z-index:9999}
#phone .card{transition:none!important}
#phone .cta{display:none!important}'''

LIST = '''() => {
  if (typeof cards==='undefined' || typeof show!=='function' || !document.getElementById('phone')) return null;
  const empty=v=>!v||/^[\\s\\u2013\\u2014-]*$/.test(v.textContent);
  return cards.map((c,i)=>({name:c.dataset.n||'', quiz:!!c.dataset.quiz,
    skip:!!c.dataset.quiz||!!c.querySelector('.cal,.clock,.yt')||
         !!c.querySelector('.receipt')&&empty(c.querySelector('.tot span:last-child'))}));
}'''

STAGE = '''([index,place,total,seconds,css]) => {
  const style=document.createElement('style');style.textContent=css;document.head.append(style);
  const phone=document.getElementById('phone');document.body.append(phone);
  show(index);clearTimeout(timer);phone.classList.remove('paused');
  const bars=document.getElementById('bars');
  while(bars.children.length>total)bars.lastChild.remove();
  while(bars.children.length<total)bars.append(bars.firstChild.cloneNode(true));
  [...bars.children].forEach((b,i)=>b.className=i<place?'done':i===place?'now':'');
  bars.children[place].firstChild.style.animationDuration=seconds+'s';
  for(const cell of cards[index].querySelectorAll('.sum .g>div'))
    if(/^[\\s\\u2013\\u2014-]*$/.test(cell.lastElementChild.textContent))cell.style.visibility='hidden';
  return document.fonts.ready.then(()=>true);
}'''

SEEK = 't => {for(const a of document.getAnimations()){a.pause();a.currentTime=t}}'


def ready():
    return PYTHON.exists() and READY.exists()


def run(*command):
    print('>', ' '.join(map(str,command[-4:])), flush=True)
    subprocess.run([str(c) for c in command], check=True)


async def spawn():
    pipe = asyncio.subprocess.PIPE
    process = await asyncio.create_subprocess_exec(sys.executable,'-c','',stdin=pipe,stdout=pipe)
    await process.communicate()


def preflight():
    """Stop early, before installing anything, where a sandbox blocks starting a browser."""
    try:
        asyncio.run(spawn())
    except OSError:
        raise RuntimeError('this sandbox blocks starting a browser. '
                           'Ask for permission to run this same command outside the sandbox') from None


def setup():
    if ready():
        print('Video tools are already installed in', HOME)
        return
    preflight()
    print('Installing the video tools in', HOME, flush=True)
    venv.create(HOME, with_pip=True)
    run(PYTHON,'-m','pip','install','--quiet','--no-cache-dir','--disable-pip-version-check',*PACKAGES)
    if subprocess.run([str(PYTHON),__file__,'--try-browser']).returncode:
        run(PYTHON,'-m','playwright','install','--only-shell','chromium')
        run(PYTHON,__file__,'--try-browser')
    READY.write_text('ok\n', encoding='utf-8')
    print('Ready. Delete this folder to remove everything:', HOME)


async def launch(p):
    """Use Chrome or Edge if present, otherwise the browser installed by --setup."""
    for channel in ('chrome','msedge',None):
        try:
            return await p.chromium.launch(channel=channel, headless=True)
        except Exception as e:
            error = e
    raise RuntimeError('No usable browser found. '+str(error).splitlines()[0])


async def try_browser():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        await (await launch(p)).close()


def pick(found, wanted):
    if wanted=='all':
        chosen = [i for i,c in enumerate(found) if not c['quiz']]
    elif wanted:
        chosen = [int(n)-1 for n in wanted.split(',')]
        if not all(0<=i<len(found) for i in chosen) or len(set(chosen))<len(chosen):
            raise ValueError(f'--cards needs different numbers from 1 to {len(found)}')
    else:
        chosen = [i for i,c in enumerate(found) if not c['skip']]
    last = len(found)-1
    return [(i, 1.6 if i==0 else 3.2 if i==last else 2.2) for i in chosen]


async def film(source, folder, wanted):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await launch(p)
        try:
            context = await browser.new_context(viewport={'width':405,'height':720}, device_scale_factor=8/3,
                                                offline=True, reduced_motion='no-preference')
            page = await context.new_page()
            await page.goto(source.as_uri())
            found = await page.evaluate(LIST)
            await page.close()
            if not found:
                raise ValueError('This file is not an AI Recap HTML')
            plan, first, jobs = pick(found,wanted), 0, []
            for place,(index,seconds) in enumerate(plan):
                jobs.append((place,index,seconds,first))
                first += round(seconds*FPS)
            gate = asyncio.Semaphore(WORKERS)

            async def shoot(place,index,seconds,start):
                async with gate:
                    page = await context.new_page()
                    await page.goto(source.as_uri())
                    await page.evaluate(STAGE,[index,place,len(plan),seconds,CSS])
                    for f in range(round(seconds*FPS)):
                        await page.evaluate(SEEK,f*1000/FPS)
                        await page.screenshot(path=folder/f'{start+f:05d}.jpg', type='jpeg', quality=93)
                    await page.close()
                    print(f'Card {index+1} done', flush=True)
            await asyncio.gather(*(shoot(*j) for j in jobs))
            return first/FPS, [i+1 for i,_ in plan]
        finally:
            await browser.close()


def make(source, output, wanted):
    import imageio_ffmpeg
    preflight()
    source, output = source.resolve(), output.resolve()
    if output.suffix.lower()!='.mp4':
        raise ValueError('The output name must end in .mp4')
    if output.exists():
        raise ValueError(f'{output} already exists')
    with tempfile.TemporaryDirectory(prefix='ai-recap-') as temp:
        folder = Path(temp)
        length, numbers = asyncio.run(film(source,folder,wanted))
        # Plain names inside the working folder keep every system's file paths safe.
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-framerate',str(FPS),'-i','%05d.jpg',
                        '-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-t',f'{length:.3f}','-vf','scale=1080:1920:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
                        '-c:v','libx264','-crf','18','-color_range','tv','-colorspace','bt709',
                        '-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-movflags','+faststart','story.mp4'],
                       cwd=folder, check=True)
        shutil.move(folder/'story.mp4', output)
    print(f'{output}\n1080x1920, {length:.1f} seconds, cards {", ".join(map(str,numbers))}, silent')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Make a vertical story video from an AI Recap HTML.')
    parser.add_argument('html', type=Path, nargs='?')
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--cards', help='"all", or card numbers such as 1,2,6,11')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--setup', action='store_true')
    parser.add_argument('--try-browser', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        if args.check:
            print('ready' if ready() else f'not installed. --setup would install {" and ".join(PACKAGES)} in {HOME}')
        elif args.setup:
            setup()
        elif args.try_browser:
            try:
                asyncio.run(try_browser())
            except Exception as e:
                parser.exit(1,str(e).splitlines()[0]+'\n')
        elif not args.html or not args.output:
            parser.error('give the recap HTML and a new .mp4 name')
        elif not ready():
            parser.error('the video tools are not installed. Ask the user, then run --setup')
        elif Path(sys.prefix).resolve()!=HOME.resolve():
            sys.exit(subprocess.run([str(PYTHON),'-X','utf8',__file__,*sys.argv[1:]]).returncode)
        else:
            make(args.html,args.output,args.cards)
    except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as e:
        parser.exit(1,f'error: {e}\n')
