"""Every string the interface shows, in English and Arabic.

One language is active at a time and nothing is mixed: when Arabic is chosen
the whole window (including its direction) is Arabic.
"""

LANGUAGES = ("en", "ar")

LANGUAGE_LABELS = {"en": "English", "ar": "العربية"}

STRINGS = {
    # ---- shell / branding
    "app_name": ("Advanced To-Do List", "قائمة المهام المتقدمة"),
    "tagline": ("Plan the day. Finish what matters.", "خطّط يومك. وخلّص اللي يهم."),
    "login_subtitle": ("Sign in to your tasks", "ادخل على مهامك"),
    "register_subtitle": ("Create your account", "اعمل حسابك"),
    # ---- auth
    "username": ("Username", "اسم المستخدم"),
    "password": ("Password", "كلمة السر"),
    "sign_in": ("Sign in", "دخول"),
    "create_account": ("Create account", "إنشاء حساب"),
    "have_account": ("Already have an account? Sign in", "عندك حساب؟ ادخل"),
    "no_account": ("New here? Create an account", "أول مرة؟ اعمل حساب"),
    "err_empty": ("Enter a username and a password.", "اكتب اسم المستخدم وكلمة السر."),
    "err_user_exists": ("That username is taken.", "اسم المستخدم ده موجود بالفعل."),
    "err_no_user": ("No account with that username.", "مفيش حساب بالاسم ده."),
    "err_bad_password": ("Wrong password.", "كلمة السر غلط."),
    "err_login": ("Could not sign in.", "مش قادر أدخّلك."),
    "err_short_password": ("Use at least 4 characters for the password.",
                           "خلي كلمة السر 4 حروف على الأقل."),
    "welcome_back": ("Welcome back, {name}", "أهلاً بيك تاني، {name}"),
    "account_created": ("Account created. You're in.", "اتعمل الحساب. دخلتك."),
    # ---- navigation
    "nav_all": ("All tasks", "كل المهام"),
    "nav_today": ("Today", "النهاردة"),
    "nav_upcoming": ("Upcoming", "القادم"),
    "nav_done": ("Completed", "المكتملة"),
    "nav_stats": ("Progress", "التقدم"),
    "nav_focus": ("Focus", "التركيز"),
    "nav_toggl": ("Toggl time", "وقت توجل"),
    "nav_phone": ("Phone list", "قائمة التليفون"),
    "settings_first_day": ("First day of the week", "أول يوم في الأسبوع"),
    "settings_daily_goal": ("Tasks a day", "مهام في اليوم"),
    "settings_clock24": ("Use a 24-hour clock", "استخدم ساعة 24"),
    "stats_done_today": ("Done today / daily goal", "خلصت النهاردة / هدف اليوم"),
    "stats_streak": ("Day streak", "أيام متتابعة"),
    "stats_total_done": ("Finished", "مكتملة"),
    "stats_open": ("Still open", "لسه مفتوحة"),
    "stats_week": ("THE LAST SEVEN DAYS", "آخر سبع أيام"),
    "stats_heat": ("THE LAST TWELVE WEEKS", "آخر اتناشر أسبوع"),
    "det_open": ("Details", "التفاصيل"),
    "repeat_day": ("every day", "كل يوم"),
    "repeat_week": ("every week", "كل أسبوع"),
    "repeat_month": ("every month", "كل شهر"),
    "repeat_year": ("every year", "كل سنة"),
    "saved": ("Saved", "اتحفظت"),
    "det_title": ("Task details", "تفاصيل المهمة"),
    "det_sub": ("Notes, steps, repeat and reminders", "ملاحظات وخطوات وتكرار وتنبيهات"),
    "det_notes": ("Notes", "ملاحظات"),
    "det_notes_ph": ("Anything worth remembering about this task",
                     "أي حاجة تستاهل تفتكرها عن المهمة دي"),
    "det_steps": ("Steps", "الخطوات"),
    "det_add_step": ("Add a step", "ضيف خطوة"),
    "det_step_ph": ("What is the step?", "الخطوة إيه؟"),
    "det_repeat": ("Repeat", "التكرار"),
    "det_never": ("Never", "مفيش"),
    "det_daily": ("Every day", "كل يوم"),
    "det_weekly": ("Every week", "كل أسبوع"),
    "det_monthly": ("Every month", "كل شهر"),
    "det_yearly": ("Every year", "كل سنة"),
    "det_every": ("Every", "كل"),
    "det_star": ("Star this task", "نجّم المهمة"),
    "det_due": ("Due date", "تاريخ الاستحقاق"),
    "det_no_due": ("No date", "بدون تاريخ"),
    "det_reminders": ("Reminders", "التنبيهات"),
    "det_add_reminder": ("Add a reminder", "ضيف تنبيه"),
    "det_none_yet": ("None yet", "مفيش لسه"),
    "nav_calendar": ("Calendar", "التقويم"),
    "cal_prev": ("Previous month", "الشهر اللي فات"),
    "cal_next": ("Next month", "الشهر اللي جاي"),
    "cal_today": ("Today", "النهاردة"),
    "cal_add_day": ("Add to this day", "إضافة لليوم ده"),
    "cal_none": ("Nothing on this day", "مفيش حاجة في اليوم ده"),
    "cal_none_hint": ("Add a task to this day and it shows up here.",
                      "ضيف مهمة على اليوم ده وهتظهر هنا."),
    "categories": ("Categories", "التصنيفات"),
    "new_category": ("New category", "تصنيف جديد"),
    "category_name": ("Category name", "اسم التصنيف"),
    "all_categories": ("All categories", "كل التصنيفات"),
    # ---- list / composer
    "search_placeholder": ("Search tasks or #tags", "ابحث في المهام أو #وسوم"),
    "new_task_placeholder": ('What needs doing?  try  "tomorrow 5pm #work"',
                             'محتاج تعمل إيه؟  جرب  "بكرة 5 العصر #شغل"'),
    "add": ("Add", "إضافة"),
    "importance": ("Importance", "الأهمية"),
    "imp_0": ("None", "بدون"),
    "imp_1": ("Low", "منخفضة"),
    "imp_2": ("Medium", "متوسطة"),
    "imp_3": ("High", "عالية"),
    "importance_0": ("No importance", "بدون أهمية"),
    "importance_1": ("Low importance", "أهمية منخفضة"),
    "importance_2": ("Medium importance", "أهمية متوسطة"),
    "importance_3": ("High importance", "أهمية عالية"),
    "category": ("Category", "التصنيف"),
    "general": ("General", "عام"),
    "reminders": ("Reminders", "التذكيرات"),
    "set_reminder": ("Set reminder", "ضبط تذكير"),
    "delete": ("Delete", "حذف"),
    "edit": ("Rename", "تغيير الاسم"),
    "task_placeholder": ("Your task", "نص المهمة"),
    # ---- states
    "empty_all": ("Nothing here yet", "مفيش حاجة هنا لسه"),
    "empty_all_hint": ("Add your first task below and it shows up here.",
                       "ضيف أول مهمة تحت وهتلاقيها هنا."),
    "empty_done": ("Nothing finished yet", "مفيش حاجة خلصت لسه"),
    "empty_done_hint": ("Tick a task and it moves here.", "علّم على مهمة وهتنتقل هنا."),
    "toggl_sub": ("Time from your own Toggl account", "وقتك من حساب توجل بتاعك"),
    "toggl_week": ("This week", "الأسبوع ده"),
    "toggl_in_range": ("In the range", "في الفترة"),
    "toggl_from": ("From", "من"),
    "toggl_to": ("To", "إلى"),
    "toggl_apply": ("Apply", "طبّق"),
    "toggl_last30": ("Last 30 days", "آخر 30 يوم"),
    "toggl_range_note": ("This range is not pulled yet. Press Refresh.",
                         "الفترة دي لسه ما اتجابتش. اضغط تحديث."),
    "toggl_export": ("Export", "تصدير"),
    "toggl_export_done": ("Saved to {path}", "اتحفظ في {path}"),
    "toggl_export_failed": ("Could not write the file: {detail}",
                            "مش قادر أكتب الملف: {detail}"),
    "toggl_top_project": ("TOP PROJECT", "أكتر بروجكت"),
    "toggl_top_subject": ("TOP SUBJECT", "أكتر مادة"),
    "toggl_insights": ("HOW THE TIME GOES", "شغلك ماشي إزاي"),
    "toggl_busiest_day": ("Busiest day", "أكتر يوم"),
    "toggl_busiest_hour": ("Busiest hour", "أكتر ساعة"),
    "toggl_active_days": ("Days with time", "أيام فيها شغل"),
    "toggl_avg_session": ("Average session", "متوسط الجلسة"),
    "toggl_longest": ("Longest session", "أطول جلسة"),
    "toggl_weekend": ("Weekend share", "نصيب الويكند"),
    "toggl_no_project": ("No project on these entries", "مفيش بروجكت على الإدخالات دي"),
    "toggl_no_subject": ("Nothing recorded yet", "لسه مفيش حاجة مسجلة"),
    "toggl_hours_label": ("{n} h", "{n} ساعة"),
    "toggl_at": ("around {hour}:00", "حوالي {hour}:00"),
    "toggl_month": ("Last 30 days", "آخر 30 يوم"),
    "toggl_by_day": ("BY DAY", "باليوم"),
    "toggl_by_task": ("BY TASK", "بالمهمة"),
    "toggl_empty": ("No time recorded in the last 30 days.",
                    "مفيش وقت مسجل في آخر 30 يوم."),
    "toggl_last_pull": ("Last pull: {when}", "آخر تحديث: {when}"),
    "toggl_never": ("Nothing pulled yet. Press Refresh to fetch your time.",
                    "لسه مفيش تحديث. اضغط تحديث عشان تجيب وقتك."),
    "toggl_pulling": ("Pulling your time from Toggl…", "بجيب وقتك من توجل…"),
    "toggl_token_saved": ("A Toggl token is saved on this machine.",
                          "في توكن توجل محفوظ على الجهاز."),
    "toggl_no_token": ("Add your Toggl token in Settings to see your time here.",
                       "ضيف توكن توجل من الإعدادات عشان تشوف وقتك هنا."),
    "toggl_token_label": ("Toggl API token", "توكن توجل"),
    "toggl_token_hint": ("Copy it from the bottom of your Toggl profile page. It is kept in "
                         "its own file on this machine and never leaves it.",
                         "انسخه من آخر صفحة حسابك في توجل. بيتحفظ في ملف لوحده على الجهاز "
                         "ومش بيطلع منه."),
    "toggl_save": ("Save token", "احفظ التوكن"),
    "toggl_remove": ("Remove", "امسح"),
    "toggl_token_ok": ("Saved. Nothing shows it again, not even this window.",
                       "اتحفظ. مش هيتعرض تاني، ولا حتى في الشباك ده."),
    "toggl_refresh": ("Refresh", "تحديث"),
    "toggl_no_description": ("No description", "من غير وصف"),
    "toggl_err_auth": ("Toggl did not accept that token. Paste a current one from your Toggl "
                       "profile page.", "توجل مش قابلة التوكن ده. انسخ واحد جديد من صفحة حسابك."),
    "toggl_err_rate": ("Toggl's free plan allows 30 requests an hour, and that limit is used "
                       "up. Try again in about {n} minutes.",
                       "الخطة المجانية في توجل بتسمح بـ30 طلب في الساعة، والحد ده خلص. "
                       "جرّب تاني بعد {n} دقيقة."),
    "toggl_err_network": ("Couldn't reach Toggl. {detail}",
                          "مش قادر أوصل توجل. {detail}"),
    "toggl_err_server": ("Toggl answered with an error. {detail}",
                         "توجل رد بخطأ. {detail}"),
    "toggl_stale": ("Showing the last pull from {when}.", "ده آخر تحديث من {when}."),
    "focus_title": ("Focus", "وقت التركيز"),
    "focus_hint": ("Pick a task, start the clock and work until you stop.",
                   "اختار مهمة، شغّل العداد، واشتغل لحد ما توقف."),
    "focus_start": ("Start", "ابدأ"),
    "focus_pause": ("Pause", "وقفة"),
    "focus_resume": ("Resume", "كمّل"),
    "focus_stop": ("Stop and save", "وقّف واحفظ"),
    "focus_no_task": ("No task picked", "من غير مهمة"),
    "focus_records": ("SESSIONS", "الجلسات"),
    "focus_minutes": ("min", "دقيقة"),
    "focus_total": ("{n} min in total", "{n} دقيقة في الإجمالي"),
    "focus_none_yet": ("Nothing yet. The first session starts when you do.",
                       "لسه مفيش. أول جلسة تبدأ لما تبدأ إنت."),
    "focus_saved": ("Saved {n} min of focus", "اتحفظت {n} دقيقة تركيز"),
    "sec_today": ("TODAY", "النهاردة"),
    "sec_prev": ("OVERDUE", "متأخرة"),
    "sec_future": ("UPCOMING", "القادم"),
    "sec_done_today": ("DONE TODAY", "خلصت النهاردة"),
    "sec_nothing_today": ("Nothing left for today.", "مفيش حاجة فاضلة النهاردة."),
    "chip_all": ("All", "الكل"),
    "sort_by": ("Sort by", "الترتيب حسب"),
    "sort_date": ("Due date", "تاريخ الاستحقاق"),
    "sort_created": ("Date created", "تاريخ الإنشاء"),
    "sort_alpha": ("Name", "الاسم"),
    "sort_manual": ("Manual", "يدوي"),
    "empty_today": ("Nothing due today", "مفيش حاجة النهاردة"),
    "empty_today_hint": ("Set a reminder for today to see it here.",
                         "حدّد تذكير النهاردة وهتشوفها هنا."),
    "empty_upcoming": ("No upcoming reminders", "مفيش تذكيرات جاية"),
    "empty_upcoming_hint": ("Reminders you schedule for later appear here.",
                            "التذكيرات اللي بتحددها لبعدين بتظهر هنا."),
    "empty_search": ("No match for \"{q}\"", "مفيش نتيجة لـ \"{q}\""),
    "empty_search_hint": ("Try another word, or a #tag.", "جرّب كلمة تانية أو #وسم."),
    "empty_category": ("Nothing in {name}", "مفيش حاجة في {name}"),
    "empty_category_hint": ("Add a task while this category is selected.",
                            "ضيف مهمة والتصنيف ده متحدد."),
    "count_tasks": ("{n} task", "{n} مهمة"),
    "count_tasks_plural": ("{n} tasks", "{n} مهام"),
    "progress": ("{done} of {total} done", "خلصت {done} من {total}"),
    "reminder_at": ("Reminder {when}", "تذكير {when}"),
    "tomorrow_short": ("Tomorrow", "بكرة"),
    # ---- reminders
    "reminder_title": ("Set a reminder", "ضبط تذكير"),
    "reminder_date": ("Date", "التاريخ"),
    "reminder_time": ("Time", "الوقت"),
    "reminder_future": ("Pick a time in the future.", "اختار وقت في المستقبل."),
    "reminder_saved": ("Reminder set for {when}", "التذكير اتظبط على {when}"),
    "notification_title": ("Task reminder", "تذكير بمهمة"),
    "notification_body": ("{task}", "{task}"),
    "ok": ("OK", "موافق"),
    "cancel": ("Cancel", "إلغاء"),
    "save": ("Save", "حفظ"),
    "close": ("Close", "قفل"),
    "confirm_delete": ("Delete this task?", "تحذف المهمة دي؟"),
    "confirm_delete_body": ("\"{task}\" will be removed. This cannot be undone.",
                            "\"{task}\" هتتشال. مش هينفع ترجعها."),
    # ---- export
    "export": ("Export", "تصدير"),
    "export_excel": ("Export to Excel", "تصدير Excel"),
    "export_pdf": ("Export to PDF", "تصدير PDF"),
    "export_dialog": ("Save tasks", "حفظ المهام"),
    "export_done": ("Saved to\n{path}", "اتحفظ في\n{path}"),
    "export_failed": ("Export failed:\n{err}", "التصدير فشل:\n{err}"),
    "export_empty": ("There is nothing to export yet.", "مفيش حاجة تتصدّر لسه."),
    "col_task": ("Task", "المهمة"),
    "col_status": ("Status", "الحالة"),
    "col_importance": ("Importance", "الأهمية"),
    "col_category": ("Category", "التصنيف"),
    "col_reminders": ("Reminders", "التذكيرات"),
    "col_due": ("Due", "الاستحقاق"),
    "col_steps": ("{done} of {total} steps", "{done} من {total} خطوات"),
    "status_done": ("Done", "خلصت"),
    "status_open": ("Open", "مفتوحة"),
    "pdf_title": ("Task report", "تقرير المهام"),
    "pdf_for": ("Tasks for {name}", "مهام {name}"),
    "pdf_generated": ("Generated {when}", "اتولّد في {when}"),
    "pdf_page": ("Page {index} of {total}", "صفحة {index} من {total}"),
    "pdf_due": ("Due", "الاستحقاق"),
    "pdf_no_date": ("No date", "بدون تاريخ"),
    "pdf_overdue": ("Overdue", "متأخرة"),
    "pdf_inside": ("Inside this report", "ما في هذا التقرير"),
    "pdf_tasks": ("Tasks", "المهام"),
    "pdf_reminder": ("Reminder", "تنبيه"),
    "toggl_range_line": ("From {start} to {end}", "من {start} إلى {end}"),
    "toggl_export_csv": ("Export as CSV", "تصدير CSV"),
    "toggl_export_pdf": ("Export as PDF", "تصدير PDF"),
    # ---- toggl
    "toggl": ("Toggl Track", "Toggl Track"),
    "toggl_open": ("Open Toggl Track", "افتح Toggl Track"),
    "toggl_missing": ("Toggl Track isn't installed here.\n\nLooked in:\n{paths}\n\n"
                      "Install it, or point me at TogglDesktop.exe.",
                      "برنامج Toggl Track مش متسطّب هنا.\n\nبحثت في:\n{paths}\n\n"
                      "سطّبه، أو حدّد لي مسار TogglDesktop.exe."),
    "toggl_locate": ("Locate Toggl…", "حدّد مسار Toggl…"),
    "toggl_failed": ("Could not start Toggl Track:\n{err}", "مش قادر أشغّل Toggl Track:\n{err}"),
    "toggl_windows_only": ("Launching Toggl Track is a Windows feature.",
                           "تشغيل Toggl Track متاح على ويندوز بس."),
    "choose_exe": ("Choose TogglDesktop.exe", "اختار TogglDesktop.exe"),
    "executables": ("Programs (*.exe)", "البرامج (*.exe)"),
    # ---- the phone list
    "phone_sub": ("The tasks on your phone, read only for now",
                  "مهام التليفون، قراءة بس دلوقتي"),
    "phone_refresh": ("Refresh", "تحديث"),
    "phone_unlink": ("Unlink", "افصل"),
    "phone_key": ("Key", "المفتاح"),
    "phone_key_hint": ("Paste the key, or the whole app link",
                       "الصق المفتاح، أو لينك التطبيق كله"),
    "phone_link": ("Link", "اربط"),
    "phone_readonly": ("Read only: this page shows the phone's tasks and changes nothing "
                       "on either side yet.",
                       "قراءة بس: الصفحة دي بتوري مهام التليفون ومش بتغيّر حاجة في أي "
                       "ناحية لسه."),
    "phone_total": ("On the phone", "على التليفون"),
    "phone_open": ("Open", "مفتوحة"),
    "phone_done": ("Done", "خلصت"),
    "phone_starred": ("Starred", "معلّمة"),
    "phone_list": ("Phone tasks", "مهام التليفون"),
    "phone_linked": ("Linked to {host}", "مربوط بـ {host}"),
    "phone_not_linked": ("Not linked yet", "مش مربوط لسه"),
    "phone_store_sealed": ("The key is sealed with Windows and stays on this account.",
                           "المفتاح متشفر بويندوز وعلى الحساب ده بس."),
    "phone_store_plain": ("The key is in a file only you can read.",
                           "المفتاح في ملف تقدر تقراه لوحدك."),
    "phone_last_pull": ("last pull {when}", "آخر سحب {when}"),
    "phone_rev": ("rev {rev}", "إصدار {rev}"),
    "phone_empty": ("The phone list is empty.", "قائمة التليفون فاضية."),
    "phone_hint": ("Paste the link from the phone app, or its key, to see the phone's "
                   "tasks here.",
                   "الصق لينك تطبيق التليفون، أو المفتاح بتاعه، عشان تشوف مهامه هنا."),
    "phone_steps": ("{done}/{total} steps", "{done}/{total} خطوات"),
    "phone_pulling": ("Reading the phone list…", "بقرأ قائمة التليفون…"),
    "phone_no_key": ("Paste a key first.", "الصق المفتاح الأول."),
    "phone_link_nokey": ("That link has no key in it. Paste the link again, or the key on "
                         "its own.",
                         "اللينك ده مفيهوش مفتاح. الصق اللينك تاني، أو المفتاح لوحده."),
    "phone_err_auth": ("The key was refused. Check it and try again.",
                       "المفتاح اترفض. راجعه وجرب تاني."),
    "phone_err_network": ("Could not reach the phone list: {detail}",
                          "مش قادر أوصل لقائمة التليفون: {detail}"),
    "phone_err_bad": ("The phone list sent something this build cannot read.",
                      "قائمة التليفون بعتت حاجة النسخة دي مش قادرة تقراها."),
    "phone_err_server": ("The phone list answered with an error: {detail}",
                         "قائمة التليفون ردّت بخطأ: {detail}"),
    "phone_make_code": ("Make a code", "اعمل كود"),
    "phone_code_ready": ("Code: {code}", "الكود: {code}"),
    "phone_code_hint": ("Open the phone app, Settings, Laptop link, and paste this code there. "
                        "Then press Refresh here.",
                        "افتح التطبيق على الموبايل، الإعدادات، ربط اللابتوب، والصق الكود ده هناك. "
                        "بعدها اضغط تحديث هنا."),
    "phone_copy_code": ("Copy", "انسخ"),
    "phone_err_revoked": ("That code was cancelled in the phone app. Make a new one there and "
                          "paste it here.",
                          "الكود ده اتلغى من التطبيق. اعمل كود جديد من هناك والصقه هنا."),
    "phone_err_notfound": ("Nothing is saved under this code yet. Paste it in the phone first, "
                           "then press Refresh.",
                           "مفيش حاجة محفوظة تحت الكود ده لسه. الصقه في الموبايل الأول وبعدين "
                           "اضغط تحديث."),
    "phone_stale": ("Showing the last copy, from {when}.",
                    "معروض آخر نسخة، من {when}."),
    # ---- settings
    "settings": ("Settings", "الإعدادات"),
    "settings_appearance": ("Appearance", "الشكل"),
    "settings_language": ("Language", "اللغة"),
    "settings_theme": ("Theme", "الثيم"),
    "theme_dark": ("Midnight", "ليلي"),
    "theme_light": ("Daylight", "نهاري"),
    "settings_integrations": ("Integrations", "الربط ببرامج"),
    "settings_data": ("Your data", "بياناتك"),
    "settings_data_hint": ("Accounts, tasks and pictures are stored in this folder:",
                           "الحسابات والمهام والصور محفوظة في الفولدر ده:"),
    "settings_about": ("About", "عن البرنامج"),
    "about_line": ("{app} {version} · built by {author}", "{app} {version} · من {author}"),
    "open_folder": ("Open folder", "افتح الفولدر"),
    "toggl_path": ("Toggl Desktop path", "مسار Toggl Desktop"),
    "auto_detect": ("Detected automatically", "بيتحدد أوتوماتيك"),
    "not_found": ("Not found", "مش موجود"),
    # ---- profile
    "profile_picture": ("Profile picture", "صورة الحساب"),
    "change_picture": ("Change picture", "تغيير الصورة"),
    "choose_picture": ("Choose a picture", "اختار صورة"),
    "images_filter": ("Images (*.png *.jpg *.jpeg *.bmp *.webp)", "صور (*.png *.jpg *.jpeg *.bmp *.webp)"),
    "no_picture": ("No picture yet", "مفيش صورة لسه"),
    "picture_failed": ("Could not use that picture:\n{err}", "مش قادر أستخدم الصورة دي:\n{err}"),
    # ---- misc
    "sign_out": ("Sign out", "تسجيل الخروج"),
    "language_switch": ("العربية", "English"),
    "switch_theme": ("Switch theme", "غيّر الثيم"),
    "menu": ("Menu", "القائمة"),
    "tray_open": ("Open", "فتح"),
    "tray_quit": ("Quit", "خروج"),
    "task_added": ("Task added", "المهمة اتضافت"),
    "task_deleted": ("Task deleted", "المهمة اتشالت"),
    "error": ("Something went wrong", "حصلت مشكلة"),
    "greeting_morning": ("Good morning", "صباح الخير"),
    "greeting_afternoon": ("Good afternoon", "نهارك سعيد"),
    "greeting_evening": ("Good evening", "مساء الخير"),
}


class I18n:
    """Holds the active language; every widget asks it for text."""

    def __init__(self, language="en"):
        self.language = language if language in LANGUAGES else "en"

    @property
    def is_rtl(self):
        return self.language == "ar"

    def set(self, language):
        if language in LANGUAGES:
            self.language = language

    def toggle(self):
        self.set("ar" if self.language == "en" else "en")
        return self.language

    def tr(self, key, **kwargs):
        pair = STRINGS.get(key)
        if pair is None:
            return key
        text = pair[1] if self.language == "ar" else pair[0]
        if kwargs:
            try:
                return text.format(**kwargs)
            except (KeyError, IndexError):
                return text
        return text

    def plural_tasks(self, n):
        return self.tr("count_tasks" if n == 1 else "count_tasks_plural", n=n)


# The process-wide instance. Modules import this object, not the class.
i18n = I18n()


def tr(key, **kwargs):
    return i18n.tr(key, **kwargs)


DEFAULT_CATEGORY = "General"


def category_label(name):
    """The stored default category is shown in the active language."""
    if name == DEFAULT_CATEGORY:
        return i18n.tr("general")
    return name


MONTHS = {
    "en": ("January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"),
    "ar": ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
           "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"),
}

WEEKDAYS = {
    "en": ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"),
    "ar": ("أحد", "اثنين", "ثلاثاء", "أربعاء", "خميس", "جمعة", "سبت"),
}


def month_name(month):
    """1-12 in the active language."""
    return MONTHS.get(i18n.language, MONTHS["en"])[month - 1]


def weekday_names():
    return WEEKDAYS.get(i18n.language, WEEKDAYS["en"])
