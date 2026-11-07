import java.lang.reflect.*;
import java.nio.ByteBuffer;
import java.util.zip.CRC32;

/** Normal Android shell diagnostic: real hardware AVC decode, no UI or keys. */
public final class PortkitMediaDecodeProbe {
    static final Class<?>[] NONE = new Class<?>[0];
    static Object call(Object receiver, String name, Class<?>[] types, Object... args) throws Exception {
        Class<?> type = receiver instanceof Class<?> ? (Class<?>) receiver : receiver.getClass();
        return type.getMethod(name, types).invoke(receiver instanceof Class<?> ? null : receiver, args);
    }
    public static void main(String[] args) {
        Object extractor = null, codec = null;
        boolean started = false;
        try {
            Class<?> listClass=Class.forName("android.media.MediaCodecList");
            Object list=listClass.getConstructor(int.class).newInstance(1);
            Object[] infos=(Object[])call(list,"getCodecInfos",NONE);
            String selected=null;
            for(Object info:infos) {
                if((Boolean)call(info,"isEncoder",NONE)) continue;
                String name=(String)call(info,"getName",NONE);
                for(String mime:(String[])call(info,"getSupportedTypes",NONE)) {
                    if(!"video/avc".equals(mime))continue;
                    boolean hw=(Boolean)call(info,"isHardwareAccelerated",NONE);
                    System.out.println("AVC_DECODER="+name+" HARDWARE="+hw);
                    if(hw && name.toLowerCase().contains("exynos") && selected==null)selected=name;
                }
            }
            if(selected==null)throw new IllegalStateException("No Exynos hardware AVC decoder advertised");
            System.out.println("SELECTED_HARDWARE_DECODER="+selected);
            Class<?> extractorClass=Class.forName("android.media.MediaExtractor");
            extractor=extractorClass.getConstructor().newInstance();
            call(extractor,"setDataSource",new Class<?>[]{String.class},args[0]);
            int count=(Integer)call(extractor,"getTrackCount",NONE), track=-1;
            Object format=null;
            for(int i=0;i<count;i++) {
                Object f=call(extractor,"getTrackFormat",new Class<?>[]{int.class},i);
                String mime=(String)call(f,"getString",new Class<?>[]{String.class},"mime");
                if("video/avc".equals(mime)){track=i;format=f;break;}
            }
            if(track<0)throw new IllegalStateException("AVC sample track absent");
            call(extractor,"selectTrack",new Class<?>[]{int.class},track);
            Class<?> codecClass=Class.forName("android.media.MediaCodec");
            codec=call(codecClass,"createByCodecName",new Class<?>[]{String.class},selected);
            Class<?> formatClass=Class.forName("android.media.MediaFormat");
            call(codec,"configure",new Class<?>[]{formatClass,Class.forName("android.view.Surface"),Class.forName("android.media.MediaCrypto"),int.class},format,null,null,0);
            call(codec,"start",NONE);started=true;
            Class<?> infoClass=Class.forName("android.media.MediaCodec$BufferInfo");
            Object info=infoClass.getConstructor().newInstance();
            CRC32 crc=new CRC32();int frames=0;boolean inputDone=false,outputDone=false;
            long deadline=System.nanoTime()+20000000000L;
            while(!outputDone && System.nanoTime()<deadline) {
                if(!inputDone) {
                    int index=(Integer)call(codec,"dequeueInputBuffer",new Class<?>[]{long.class},10000L);
                    if(index>=0) {
                        ByteBuffer buffer=(ByteBuffer)call(codec,"getInputBuffer",new Class<?>[]{int.class},index);
                        buffer.clear();
                        int size=(Integer)call(extractor,"readSampleData",new Class<?>[]{ByteBuffer.class,int.class},buffer,0);
                        long pts=size<0?0L:(Long)call(extractor,"getSampleTime",NONE);
                        call(codec,"queueInputBuffer",new Class<?>[]{int.class,int.class,int.class,long.class,int.class},index,0,Math.max(size,0),pts,size<0?4:0);
                        if(size<0)inputDone=true;else call(extractor,"advance",NONE);
                    }
                }
                int index=(Integer)call(codec,"dequeueOutputBuffer",new Class<?>[]{infoClass,long.class},info,10000L);
                if(index==-2)System.out.println("DECODED_OUTPUT_FORMAT="+call(codec,"getOutputFormat",NONE));
                if(index>=0) {
                    int size=infoClass.getField("size").getInt(info),offset=infoClass.getField("offset").getInt(info);
                    int flags=infoClass.getField("flags").getInt(info);
                    if(size>0) {
                        ByteBuffer pixels=(ByteBuffer)call(codec,"getOutputBuffer",new Class<?>[]{int.class},index);
                        if(pixels==null)throw new IllegalStateException("No decoded pixel buffer");
                        pixels=pixels.duplicate();pixels.position(offset);pixels.limit(offset+size);crc.update(pixels);frames++;
                    }
                    call(codec,"releaseOutputBuffer",new Class<?>[]{int.class,boolean.class},index,false);
                    outputDone=(flags&4)!=0;
                }
            }
            System.out.println("DECODED_FRAMES="+frames+" PIXEL_CRC32="+crc.getValue()+" EOS="+outputDone);
            if(!outputDone || frames!=12)throw new IllegalStateException("Expected all12 frames and genuine EOS");
            System.out.println("PORTKIT_EXYNOS_AVC_DECODE_PASS");
        } catch(Throwable error) {
            System.out.println("PORTKIT_EXYNOS_AVC_DECODE_FAIL");error.printStackTrace(System.out);
        } finally {
            if(codec!=null){try{if(started)call(codec,"stop",NONE);}catch(Throwable ignored){}try{call(codec,"release",NONE);}catch(Throwable ignored){}}
            if(extractor!=null)try{call(extractor,"release",NONE);}catch(Throwable ignored){}
        }
    }
}
