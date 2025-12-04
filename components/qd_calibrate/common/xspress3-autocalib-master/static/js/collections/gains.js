define(['backbone.paginator', 'models/gain', 'utils/kvcollection'], function(PageableCollection, Gain, KVCollection) {

    return PageableCollection.extend(_.extend({}, KVCollection, {
        url: '/server/gains',

        model: Gain,
        mode: 'client',

        keyAttribute: 'title',
        valueAttribute: 'gainid',
       
        state: {
            pageSize: 9999,
        },
    }))
  
})