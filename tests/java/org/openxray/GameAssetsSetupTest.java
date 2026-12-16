package org.openxray;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public final class GameAssetsSetupTest {
    static final byte[] BASE=("$app_data_root$ = true|false|$fs_root$|_appdata_\\\n"
            +"$game_data$ = false|true|$fs_root$|gamedata\\\n"
            +"$game_scripts$ = true|false|$game_data$|scripts\\\n").getBytes(StandardCharsets.ISO_8859_1);
    static void require(boolean value,String msg){if(!value)throw new AssertionError(msg);}
    static void put(File f,String value)throws Exception{f.getParentFile().mkdirs();Files.write(f.toPath(),value.getBytes(StandardCharsets.ISO_8859_1));}
    static void reject(RunnableWithException f)throws Exception{try{f.run();throw new AssertionError("Expected IOException");}catch(IOException expected){}}
    interface RunnableWithException{void run()throws Exception;}
    public static void main(String[] args)throws Exception {
        File tmp=Files.createTempDirectory("wot-test").toFile();
        try {
            File src=new File(tmp,"source"),dest=new File(tmp,"profiles");
            put(new File(src,"resources/resources.db0"),"archive-fixture");
            put(new File(src,"gamedata/scripts/example.script"),"fixture");
            put(new File(src,"bin/xrEngine.exe"),"ignored");
            File original=new File(src,"fsgame.ltx");
            put(original,"$app_data_root$ = true|false|C:\\old\\\n$game_data$ = false|true|$fs_root$|gamedata\\\n");
            byte[] before=Files.readAllBytes(original.toPath());
            File parent=GameAssetsSetup.prepare(src,dest,BASE,p->{},()->false);
            File cop=new File(parent,"cop");
            require(GameAssetsSetup.ready(cop),"profile ready");
            require(!new File(cop,"bin/xrEngine.exe").exists(),"no Windows binary");
            require(Arrays.equals(before,Files.readAllBytes(original.toPath())),"source unchanged");
            require(new String(Files.readAllBytes(new File(cop,"fsgame.ltx").toPath()),StandardCharsets.ISO_8859_1).contains("_appdata_"),"appdata portable");
            require(GameAssetsSetup.prepare(parent,dest,BASE,p->{},()->false).equals(parent),"prepared profile reused");
            reject(()->GameAssetsSetup.prepare(src,new File(src,"nested"),BASE,p->{},()->false));
            reject(()->GameAssetsSetup.prepare(src,dest,BASE,p->{},()->true));
            reject(()->GameAssetsSetup.config("$game_data$=false|true|$fs_root$|../outside".getBytes(StandardCharsets.ISO_8859_1),BASE));
            reject(()->GameAssetsSetup.config("$game_data$=false|true|$fs_root$|gamedata\n$game_data$=false|true|$fs_root$|gamedata".getBytes(StandardCharsets.ISO_8859_1),BASE));
            File empty=new File(tmp,"empty");empty.mkdirs();
            reject(()->GameAssetsSetup.prepare(empty,dest,BASE,p->{},()->false));
            System.out.println("GameAssetsSetup: 8 fixture checks passed");
        } finally {
            try(java.util.stream.Stream<Path> paths=Files.walk(tmp.toPath())){
                for(Path p:(Iterable<Path>)paths.sorted(Comparator.reverseOrder())::iterator)Files.deleteIfExists(p);
            }
        }
    }
}
