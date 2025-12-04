define(['backbone.paginator', 'models/playback', 'utils/kvcollection'], function(PageableCollection, Playback, KVCollection) {

    return PageableCollection.extend(_.extend({}, KVCollection, {
        url: '/server/playback',

        model: Playback,
        mode: 'client',

        keyAttribute: 'title',
        valueAttribute: 'file',

        comparator: 'title',
                                      
        state: {
            pageSize: 9999,
        },
    }))
  
})