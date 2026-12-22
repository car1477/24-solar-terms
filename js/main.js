/* =========================================================
   一岁四时 · 二十四色
   原生 JS：圆盘、换色、展开、对比、小测、滚动进度
   ========================================================= */

(function () {
  'use strict';

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (selector, context = document) => context.querySelector(selector);
  const $$ = (selector, context = document) => Array.from(context.querySelectorAll(selector));

  const cards = $$('.term-card');
  const navLinks = $$('.nav-scroll a');
  const sections = ['prologue', 'spring', 'summer', 'autumn', 'winter', 'gallery', 'quiz']
    .map((id) => document.getElementById(id))
    .filter(Boolean);

  const getSwatch = (card) => card.style.getPropertyValue('--swatch').trim();

  /* ---------------------------------------------------------
     Hero palette：把 24 个色块排成一条色带
     --------------------------------------------------------- */
  const heroPalette = $('#hero-palette');
  if (heroPalette) {
    cards.forEach((card) => {
      const chip = document.createElement('span');
      chip.style.setProperty('--c', getSwatch(card));
      chip.setAttribute('title', `${card.dataset.term} · ${card.dataset.color}`);
      heroPalette.appendChild(chip);
    });
  }

  /* ---------------------------------------------------------
     二十四节气圆盘
     --------------------------------------------------------- */
  const dial = $('#solar-dial');

  if (dial) {
    const dialTerms = $('#dial-terms');
    const center = $('.dial__center', dial);
    const centerKicker = center ? $('span', center) : null;
    const centerMain = center ? $('strong', center) : null;
    const centerSub = center ? $('small', center) : null;

    const defaultCenter = {
      kicker: '太阳黄经',
      main: '15°',
      sub: '一个节气'
    };

    const setCenter = (kicker, main, sub) => {
      if (centerKicker) centerKicker.textContent = kicker;
      if (centerMain) centerMain.textContent = main;
      if (centerSub) centerSub.textContent = sub;
    };

    const resetCenter = () => {
      setCenter(defaultCenter.kicker, defaultCenter.main, defaultCenter.sub);
    };

    const clearActive = () => {
      $$('.dial__term', dial).forEach((button) => button.classList.remove('is-active'));
    };

    cards.forEach((card, index) => {
      const term = card.dataset.term;
      const date = card.dataset.date;
      const longitude = (315 + index * 15) % 360;

      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'dial__term';
      button.dataset.card = card.id;
      button.textContent = term;
      button.style.setProperty('--angle', `${index * 15}deg`);
      if (index % 3 === 0) button.classList.add('is-major');
      button.setAttribute('aria-label', `${term}，太阳黄经 ${longitude} 度，${date}，跳到对应色卡`);

      const activate = () => {
        clearActive();
        button.classList.add('is-active');
        setCenter(term, `${longitude}°`, date);
      };

      const deactivate = () => {
        button.classList.remove('is-active');
        if (!dial.querySelector('.dial__term.is-active')) resetCenter();
      };

      button.addEventListener('pointerenter', activate);
      button.addEventListener('pointerleave', deactivate);
      button.addEventListener('focus', activate);
      button.addEventListener('blur', deactivate);

      button.addEventListener('click', () => {
        const targetCard = document.getElementById(button.dataset.card);
        if (!targetCard) return;

        const toggle = $('.term-card__toggle', targetCard);
        if (toggle && toggle.getAttribute('aria-expanded') === 'false') {
          toggle.click();
        }

        const scroll = () => {
          targetCard.scrollIntoView({
            behavior: reduceMotion ? 'auto' : 'smooth',
            block: 'center'
          });
          targetCard.classList.add('is-highlight');
          window.setTimeout(() => targetCard.classList.remove('is-highlight'), 1800);
        };

        window.requestAnimationFrame(scroll);
      });

      if (dialTerms) dialTerms.appendChild(button);
    });

    /* 最外层装饰刻度随页面滚动缓慢旋转，带阻尼；色环与节气标签保持对齐 */
    const rotor = $('.dial__orbit', dial);
    if (rotor && !reduceMotion) {
      let rotorTarget = 0;
      let rotorCurrent = 0;
      let rotorRaf = null;

      const step = () => {
        rotorCurrent += (rotorTarget - rotorCurrent) * 0.075;

        if (Math.abs(rotorTarget - rotorCurrent) < 0.01) {
          rotorCurrent = rotorTarget;
          rotor.style.transform = `rotate(${rotorCurrent}deg)`;
          rotorRaf = null;
          return;
        }

        rotor.style.transform = `rotate(${rotorCurrent}deg)`;
        rotorRaf = window.requestAnimationFrame(step);
      };

      window.setDialRotorTarget = (scrollY) => {
        rotorTarget = scrollY * 0.05;
        if (!rotorRaf) rotorRaf = window.requestAnimationFrame(step);
      };
    }
  }

  /* ---------------------------------------------------------
     可展开的节气色卡
     --------------------------------------------------------- */
  $$('.term-card__toggle').forEach((toggle) => {
    toggle.addEventListener('click', () => {
      const expanded = toggle.getAttribute('aria-expanded') === 'true';
      const panel = document.getElementById(toggle.getAttribute('aria-controls'));
      if (!panel) return;

      toggle.setAttribute('aria-expanded', String(!expanded));
      panel.hidden = expanded;

      const hint = $('.sr-only', toggle);
      if (hint) hint.textContent = expanded ? '展开三候' : '收起三候';
    });
  });

  /* ---------------------------------------------------------
     四季照片条轻微视差
     --------------------------------------------------------- */
  const parallaxItems = $$('[data-parallax]');

  const updateParallax = () => {
    if (reduceMotion || !parallaxItems.length) return;
    const vh = window.innerHeight;

    parallaxItems.forEach((item) => {
      const rect = item.getBoundingClientRect();
      if (rect.bottom < -80 || rect.top > vh + 80) return;

      const progress = (rect.top + rect.height / 2 - vh / 2) / vh;
      item.style.setProperty('--parallax', `${progress * 12}px`);
    });
  };

  /* ---------------------------------------------------------
     滚动：进度线、导航、当前季节
     --------------------------------------------------------- */
  const progressBar = $('#progress-bar');
  const body = document.body;
  let ticking = false;

  const updateOnScroll = () => {
    const scrollY = window.scrollY || window.pageYOffset;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const progress = docHeight > 0 ? Math.min(1, Math.max(0, scrollY / docHeight)) : 0;

    if (progressBar) progressBar.style.width = `${progress * 100}%`;

    body.classList.toggle('nav-scrolled', scrollY > 60);

    const marker = window.innerHeight * 0.38;
    let current = null;

    sections.forEach((section) => {
      const rect = section.getBoundingClientRect();
      if (rect.top <= marker) current = section;
    });

    if (current) {
      body.dataset.season = current.dataset.season || 'prologue';
      navLinks.forEach((link) => {
        link.classList.toggle('is-active', link.getAttribute('href') === `#${current.id}`);
      });
    } else {
      body.dataset.season = 'prologue';
      navLinks.forEach((link) => link.classList.remove('is-active'));
    }

    updateParallax();

    if (typeof window.setDialRotorTarget === 'function') {
      window.setDialRotorTarget(scrollY);
    }

    ticking = false;
  };

  const onScroll = () => {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(updateOnScroll);
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });

  /* ---------------------------------------------------------
     滚动进场 reveal
     --------------------------------------------------------- */
  const revealItems = $$('.reveal');

  if ('IntersectionObserver' in window && !reduceMotion) {
    const observer = new IntersectionObserver((entries, instance) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        instance.unobserve(entry.target);
      });
    }, {
      threshold: 0.12,
      rootMargin: '0px 0px -8% 0px'
    });

    revealItems.forEach((item) => observer.observe(item));
  } else {
    revealItems.forEach((item) => item.classList.add('is-visible'));
  }

  /* ---------------------------------------------------------
     v1 / v2 / v3 对比滑块
     --------------------------------------------------------- */
  $$('.compare__range').forEach((range) => {
    const compare = range.closest('.compare');
    if (!compare) return;

    const update = () => compare.style.setProperty('--pos', range.value);
    range.addEventListener('input', update);
    update();
  });

  /* ---------------------------------------------------------
     小测
     --------------------------------------------------------- */
  const quizItems = $$('.quiz__item');
  const scoreEl = $('#quiz-score');
  let solvedCount = 0;

  const explanations = [
    '二十四节气按太阳周年运动、太阳黄经每 15° 划分，是农历中的阳历成分。',
    '鹿角解、蝉始鸣、半夏生是夏至三候。',
    '霜是近地面水汽凝华形成的；霜降是节气名，不等于霜冻。'
  ];

  const hints = [
    '节气看太阳位置，不看月相。',
    '这组三候出现在北半球白昼最长的时节。',
    '注意区分天气现象与低温灾害。'
  ];

  const updateScore = () => {
    if (!scoreEl) return;
    if (solvedCount === quizItems.length) {
      scoreEl.textContent = `已答 ${solvedCount} / ${quizItems.length} · 全部答对`;
    } else {
      scoreEl.textContent = `已答 ${solvedCount} / ${quizItems.length} · 正确 ${solvedCount}`;
    }
  };

  if (scoreEl) {
    quizItems.forEach((item, index) => {
      const options = $$('.quiz__option', item);
      const feedback = $('.quiz__feedback', item);
      let solved = false;

      options.forEach((option) => {
        option.addEventListener('click', () => {
          if (solved) return;

          const isCorrect = option.dataset.correct === 'true';

          if (isCorrect) {
            solved = true;
            solvedCount += 1;
            option.classList.add('is-correct');

            options.forEach((button) => {
              button.disabled = true;
            });

            if (feedback) {
              feedback.textContent = `答对了。${explanations[index]}`;
              feedback.classList.remove('is-wrong');
              feedback.classList.add('is-correct');
            }

            updateScore();
            return;
          }

          option.classList.add('is-wrong');
          option.disabled = true;

          if (feedback) {
            feedback.textContent = `再想想：${hints[index]}`;
            feedback.classList.remove('is-correct');
            feedback.classList.add('is-wrong');
          }
        });
      });
    });
  }

  /* ---------------------------------------------------------
     古风器乐：进入页面自动尝试播放；被浏览器拦截时，
     首次点击、按键或触摸页面后开始播放。
     --------------------------------------------------------- */
  const soundToggle = $('#sound-toggle');
  const ambient = $('#ambient-audio');

  if (soundToggle && ambient) {
    ambient.volume = 0.5;
    let gestureArmed = false;
    const gestureEvents = ['pointerdown', 'keydown', 'touchstart', 'scroll'];

    const syncSoundUI = () => {
      const playing = !ambient.paused;
      soundToggle.classList.toggle('is-playing', playing);
      soundToggle.setAttribute('aria-pressed', String(playing));
      const label = playing
        ? '暂停古风器乐'
        : gestureArmed
          ? '点击页面任意处播放古风器乐'
          : '播放古风器乐';
      soundToggle.setAttribute('aria-label', label);
      soundToggle.title = label;
    };

    const removeGestureListeners = () => {
      gestureEvents.forEach((name) =>
        window.removeEventListener(name, startOnGesture)
      );
      gestureArmed = false;
    };

    const armFirstGesture = () => {
      if (gestureArmed) return;
      gestureArmed = true;
      gestureEvents.forEach((name) =>
        window.addEventListener(name, startOnGesture, {
          passive: name !== 'keydown',
        })
      );
      syncSoundUI();
    };

    const tryPlay = async () => {
      try {
        await ambient.play();
        removeGestureListeners();
        syncSoundUI();
        return true;
      } catch (err) {
        if (err && err.name !== 'NotAllowedError') {
          console.warn('古风器乐播放失败', err);
        }
        armFirstGesture();
        return false;
      }
    };

    const startOnGesture = (event) => {
      if (
        event &&
        event.target instanceof Element &&
        event.target.closest('#sound-toggle')
      ) {
        return;
      }
      removeGestureListeners();
      void tryPlay();
    };

    soundToggle.addEventListener('click', async () => {
      if (ambient.paused) {
        await tryPlay();
      } else {
        ambient.pause();
      }
    });

    ['play', 'pause', 'ended'].forEach((eventName) => {
      ambient.addEventListener(eventName, syncSoundUI);
    });
    syncSoundUI();
    void tryPlay();
  }

  /* ---------------------------------------------------------
     初始化
     --------------------------------------------------------- */
  updateScore();
  updateOnScroll();
})();
