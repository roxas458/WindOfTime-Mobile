package org.openxray;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.regex.*;

/** Local-only importer. Never changes the selected installation. */
final class GameAssetsSetup {
    private static final Set<String> DATA = new HashSet<>(Arrays.asList(
            "gamedata", "levels", "resources", "localization", "patches", "mp"));
    private static final Set<String> ARCHIVE_DIRS = new HashSet<>(Arrays.asList(
            "levels", "resources", "localization", "patches", "mp"));
    private static final Pattern ARCHIVE = Pattern.compile(".*\\.(?:db[0-9a-z]*|xdb[0-9a-z]*)$", Pattern.CASE_INSENSITIVE);
    private static final Pattern ALIAS = Pattern.compile("^\\s*(\\$[^$]+\\$)\\s*=(.*)$");
    private static final long RESERVE = 32L * 1024 * 1024;
    interface Progress { void report(int percent); }
    interface Cancel { boolean cancelled(); }

    static boolean archive(File f) {
        return f.isFile() && f.canRead() && f.length() > 0
                && !f.getName().equalsIgnoreCase("thumbs.db") && ARCHIVE.matcher(f.getName()).matches();
    }
    static int archives(File root) {
        int count = 0;
        File[] entries = root.listFiles();
        if (entries == null) return 0;
        for (File f : entries) {
            if (archive(f)) count++;
            if (ARCHIVE_DIRS.contains(f.getName()) && f.isDirectory()) {
                File[] children = f.listFiles();
                if (children != null) for (File child : children) if (archive(child)) count++;
            }
        }
        return count;
    }
    static boolean ready(File dir) {
        File marker = new File(dir, ".windof-time-profile");
        File cfg = new File(dir, "fsgame.ltx");
        return dir.isDirectory() && marker.isFile() && marker.canRead()
                && cfg.isFile() && cfg.canRead() && cfg.length() > 0 && archives(dir) > 0;
    }
    static File source(File selected) throws IOException {
        File canonical = selected.getCanonicalFile();
        File nested = new File(canonical, "cop");
        if (ready(nested)) return nested;
        if (archives(canonical) > 0) return canonical;
        if (archives(nested) > 0) return nested;
        throw new IOException("Не найдены игровые архивы .db/.xdb. Распакуйте полную установленную версию мода и выберите её папку.");
    }
    static byte[] read(InputStream stream) throws IOException {
        try (InputStream in = stream; ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) != -1) {
                if (out.size() + n > 1024 * 1024) throw new IOException("Слишком большой fsgame.ltx");
                out.write(buf, 0, n);
            }
            return out.toByteArray();
        }
    }
    static byte[] config(byte[] original, byte[] baseline) throws IOException {
        String template = new String(baseline, StandardCharsets.ISO_8859_1);
        String raw = new String(original, StandardCharsets.ISO_8859_1);
        // Keep a UTF-8 BOM if present; strip it temporarily for alias matching.
        String bom = raw.startsWith("\u00ef\u00bb\u00bf") ? "\u00ef\u00bb\u00bf" : "";
        raw = raw.substring(bom.length());
        Map<String,String> defaults = new LinkedHashMap<>();
        for (String line : template.split("\\r?\\n")) {
            Matcher match = ALIAS.matcher(line);
            if (match.matches()) defaults.put(match.group(1).toLowerCase(Locale.ROOT), line);
        }
        Set<String> seen = new HashSet<>();
        StringBuilder out = new StringBuilder(bom);
        for (String line : raw.split("\\r?\\n")) {
            String active = line.split(";", 2)[0].trim();
            Matcher match = ALIAS.matcher(active);
            if (match.matches()) {
                String key = match.group(1).toLowerCase(Locale.ROOT);
                if (!seen.add(key)) throw new IOException("Повторяющийся псевдоним в fsgame.ltx: " + key);
                if ("$app_data_root$".equals(key)) {
                    // Redirect only the copied profile's logs/saves to local appdata.
                    out.append(defaults.get(key)).append('\n');
                    continue;
                }
                String[] parts = match.group(2).split("\\|", -1);
                if (parts.length < 3 || !parts[2].trim().matches("\\$[^$]+\\$"))
                    throw new IOException("Непереносимый корневой путь: " + key);
                if (parts.length > 3) {
                    String path = parts[3].trim().replace('\\', '/');
                    if (path.startsWith("/") || path.contains(":") || path.contains("$")
                            || Arrays.asList(path.split("/")).contains(".."))
                        throw new IOException("Непереносимый путь: " + key);
                }
                if ("$game_data$".equals(key) && (!"$fs_root$".equalsIgnoreCase(parts[2].trim())
                        || parts.length < 4 || !parts[3].trim().replace('\\','/').replaceAll("/+$","").equals("gamedata")))
                    throw new IOException("Нестандартный каталог gamedata: требуется ручная настройка");
            } else if (!active.isEmpty()) {
                throw new IOException("Неподдерживаемая строка fsgame.ltx: " + active.substring(0, Math.min(60, active.length())));
            }
            out.append(line).append('\n');
        }
        for (Map.Entry<String,String> entry : defaults.entrySet())
            if (!seen.contains(entry.getKey())) out.append(entry.getValue()).append('\n');
        return out.toString().getBytes(StandardCharsets.ISO_8859_1);
    }
    private static final class Item {
        final File file; final String path; final long size;
        Item(File f, String p) { file=f; path=p; size=f.length(); }
    }
    private static void checkCancel(Cancel cancel) throws IOException {
        if (cancel.cancelled()) throw new IOException("Подготовка отменена");
    }
    private static void collect(File root, File f, String relative, List<Item> items,
                                Set<String> names, Cancel cancel) throws IOException {
        checkCancel(cancel);
        if (!f.getCanonicalFile().equals(f.getAbsoluteFile()) ||
                !f.getCanonicalPath().startsWith(root.getPath()+File.separator))
            throw new IOException("Символическая ссылка или путь вне папки: " + relative);
        if (!names.add(relative.toLowerCase(Locale.ROOT)))
            throw new IOException("Дублирующиеся имена файлов: " + relative);
        if (f.isDirectory()) {
            File[] files = f.listFiles();
            if (files == null) throw new IOException("Нет доступа к папке: " + relative);
            for (File child : files) collect(root, child, relative+"/"+child.getName(), items, names, cancel);
        } else if (f.isFile() && f.canRead()) {
            if (ARCHIVE.matcher(f.getName()).matches() && f.length()==0)
                throw new IOException("Пустой архив: " + relative);
            items.add(new Item(f,relative));
        } else throw new IOException("Не удалось прочитать: " + relative);
    }
    private static void removeOwned(File f) {
        try {
            if (f.getCanonicalFile().equals(f.getAbsoluteFile()) && f.isDirectory()) {
                File[] children=f.listFiles();
                if (children!=null) for (File child:children) removeOwned(child);
            }
            f.delete();
        } catch (IOException ignored) {}
    }
    private static void write(File file, byte[] data) throws IOException {
        try (FileOutputStream out=new FileOutputStream(file)) {out.write(data);out.getFD().sync();}
    }
    static File prepare(File chosen, File profiles, byte[] baseline, Progress progress, Cancel cancel) throws IOException {
        File root=source(chosen);
        if (ready(root) && "cop".equals(root.getName())) return root.getParentFile();
        File dest=profiles.getCanonicalFile();
        if (dest.equals(root) || dest.getPath().startsWith(root.getPath()+File.separator))
            throw new IOException("Выберите отдельную папку игры, а не корень памяти телефона.");
        List<Item> items=new ArrayList<>();
        Set<String> names=new HashSet<>();
        File[] entries=root.listFiles();
        if (entries==null) throw new IOException("Нет доступа к файлам игры");
        for (File f:entries) {
            String name=f.getName(), lower=name.toLowerCase(Locale.ROOT);
            if (f.isDirectory() && DATA.contains(lower)) {
                if (!name.equals(lower)) throw new IOException("Переименуйте папку в нижний регистр: "+name);
                collect(root,f,name,items,names,cancel);
            } else if (!lower.equals("thumbs.db") && ARCHIVE.matcher(name).matches()) {
                collect(root,f,name,items,names,cancel);
            }
        }
        File cfg=new File(root,"fsgame.ltx");
        if (cfg.exists() && (!cfg.isFile() || !cfg.canRead() || !cfg.getCanonicalFile().equals(cfg.getAbsoluteFile())))
            throw new IOException("Не удалось прочитать оригинальный fsgame.ltx");
        byte[] merged=config(cfg.isFile()?read(new FileInputStream(cfg)):new byte[0],baseline);
        long total=merged.length;
        for (Item item:items) {
            if (Long.MAX_VALUE-total<item.size) throw new IOException("Слишком много данных");
            total+=item.size;
        }
        if (!dest.isDirectory() && !dest.mkdirs()) throw new IOException("Нельзя создать папку профилей");
        if (dest.getUsableSpace()<total || dest.getUsableSpace()-total<RESERVE)
            throw new IOException("Недостаточно места. Требуется примерно "+(total/1024/1024+32)+" МБ.");
        File parent=new File(dest,"profile-"+UUID.randomUUID());
        if (!parent.mkdir()) throw new IOException("Нельзя создать профиль");
        boolean committed=false;
        try {
            File stage=new File(parent,".wot-stage");
            if (!stage.mkdir()) throw new IOException("Нельзя создать временную папку");
            byte[] buffer=new byte[256*1024];
            long copied=0; int previous=-1;
            for (Item item:items) {
                checkCancel(cancel);
                File target=new File(stage,item.path);
                File targetParent=target.getParentFile();
                if (!targetParent.isDirectory() && !targetParent.mkdirs()) throw new IOException("Не удалось создать каталог");
                if (!item.file.getCanonicalFile().equals(item.file.getAbsoluteFile())) throw new IOException("Исходный путь изменился");
                try (InputStream in=new FileInputStream(item.file); OutputStream out=new FileOutputStream(target)) {
                    int n;long written=0;
                    while ((n=in.read(buffer))!=-1) {
                        checkCancel(cancel);
                        written+=n;
                        if (written>item.size) throw new IOException("Исходный файл изменился");
                        out.write(buffer,0,n);copied+=n;
                        int percent=(int)Math.min(99,100.0*copied/Math.max(1,total));
                        if (percent!=previous) {previous=percent;progress.report(percent);}
                    }
                    if (written!=item.size) throw new IOException("Исходный файл изменился");
                }
            }
            write(new File(stage,"fsgame.ltx"),merged);
            int count=archives(stage);
            if (count==0) throw new IOException("Архивы не обнаружены в подготовленном профиле");
            checkCancel(cancel);
            write(new File(stage,".windof-time-profile"),("{\"profile\":\"wind-of-time\",\"archives\":"+count+",\"archive_format_validated\":false}\n").getBytes(StandardCharsets.UTF_8));
            File finalDir=new File(parent,"cop");
            if (finalDir.exists() || !stage.renameTo(finalDir)) throw new IOException("Не удалось завершить подготовку");
            committed=true;progress.report(100);return parent;
        } finally { if (!committed) removeOwned(parent); }
    }
}
